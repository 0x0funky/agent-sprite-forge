/**
 * Agent Sprite Forge — host plugin for DeepSeek Harness.
 *
 * The five Forge skills are read from the Agent Sprite Forge checkout's
 * `skills/` directory (sibling of this plugin) and contributed to the DSH skill
 * catalog by a dedicated `ctx.skills` provider (see skill-provider.js), so the
 * skills stay in one place and are visible even when the desktop app treats the
 * local execution host as the agent's only machine. The `skillsDir` plugin
 * option or the ASF_SKILLS_DIR environment variable can point at another
 * checkout. This entry also adds two model-facing tools that bridge the skills
 * to the local machine:
 *
 *   asf_doctor  find a usable Python runtime and report provider/toolchain readiness
 *   asf_media   run <skills>/generate2dmedia/scripts/route_media.py for the model
 *
 * No API keys are stored or echoed here: route_media.py reads them from the
 * environment or the user's media config file, exactly as it does from a shell.
 */
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { writeFile, unlink } from 'node:fs/promises'
import { homedir, tmpdir } from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { registerForgeSkills } from './skill-provider.js'

const PLUGIN_DIR = path.dirname(fileURLToPath(import.meta.url))

/**
 * Locate the Forge `skills/` directory. Explicit configuration is authoritative;
 * otherwise prefer the repository checkout (`dsh-plugin/../skills`), which
 * holds for a local bundle installed from the checkout and for a profile
 * junction pointing into it. A legacy copy inside the plugin directory is the
 * last fallback.
 */
function resolveSkillsDir(config = {}) {
  const explicit = typeof config?.skillsDir === 'string' ? config.skillsDir.trim() : ''
  if (explicit) return { path: path.resolve(PLUGIN_DIR, explicit), source: 'plugin config' }
  const fromEnv = typeof process.env.ASF_SKILLS_DIR === 'string' ? process.env.ASF_SKILLS_DIR.trim() : ''
  if (fromEnv) return { path: path.resolve(fromEnv), source: 'ASF_SKILLS_DIR' }
  const sibling = path.resolve(PLUGIN_DIR, '..', 'skills')
  const marker = path.join('generate2dmedia', 'scripts', 'route_media.py')
  if (existsSync(path.join(sibling, marker))) return { path: sibling, source: 'repository checkout' }
  const legacy = path.join(PLUGIN_DIR, 'skills')
  if (existsSync(path.join(legacy, marker))) return { path: legacy, source: 'legacy bundled copy' }
  return { path: sibling, source: 'repository checkout' }
}

const PROCESS_TIMEOUT_MS = 870_000
const MAX_CAPTURE = 96_000
const PROBE_TIMEOUT_MS = 20_000

const PROBE_CODE = [
  'import importlib.util, json, sys',
  'mods = ["PIL", "numpy", "scipy", "resvg_py"]',
  'print(json.dumps({"executable": sys.executable, "version": ".".join(sys.version.split()[:1]),',
  '  "modules": {m: bool(importlib.util.find_spec(m)) for m in mods}}))',
].join('\n')

const PROVIDER_HINT =
  'Configure an image/video provider key in the environment or the ASF media config file ' +
  '(%APPDATA%\\agent-sprite-forge\\config.json on Windows, ~/.config/agent-sprite-forge/config.json elsewhere); ' +
  'run asf_doctor to see which routes are ready. Without a key, image generation falls back to the codeart2d skill.'

function clampText(value, limit = MAX_CAPTURE) {
  const text = String(value ?? '')
  return text.length > limit ? text.slice(0, limit) + '\n...[truncated]' : text
}

function samePath(a, b) {
  return process.platform === 'win32' ? a.toLowerCase() === b.toLowerCase() : a === b
}

function runProcess(command, args, options = {}) {
  const { cwd, env = {}, timeoutMs = 120_000, signal } = options
  return new Promise(resolve => {
    let child
    try {
      child = spawn(command, args, {
        cwd: cwd || undefined,
        env: { ...process.env, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8', ...env },
        windowsHide: true,
        stdio: ['ignore', 'pipe', 'pipe'],
      })
    } catch (error) {
      resolve({ code: -1, stdout: '', stderr: String(error?.message ?? error), spawnError: true })
      return
    }
    let stdout = ''
    let stderr = ''
    let timedOut = false
    let aborted = false
    let settled = false
    const finish = result => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      if (signal && onAbort) signal.removeEventListener('abort', onAbort)
      resolve(result)
    }
    const kill = () => {
      try { child.kill() } catch { /* already gone */ }
    }
    const timer = setTimeout(() => { timedOut = true; kill() }, timeoutMs)
    const onAbort = () => { aborted = true; kill() }
    if (signal) {
      if (signal.aborted) onAbort()
      else signal.addEventListener('abort', onAbort, { once: true })
    }
    child.stdout.on('data', chunk => {
      stdout += chunk
      if (stdout.length > MAX_CAPTURE * 2) stdout = stdout.slice(-MAX_CAPTURE)
    })
    child.stderr.on('data', chunk => {
      stderr += chunk
      if (stderr.length > MAX_CAPTURE * 2) stderr = stderr.slice(-MAX_CAPTURE)
    })
    child.on('error', error => {
      finish({ code: -1, stdout, stderr: `${stderr}${error?.message ?? error}`, spawnError: true })
    })
    child.on('close', code => {
      finish({
        code: timedOut ? -2 : aborted ? -3 : code ?? -1,
        stdout,
        stderr,
        timedOut,
        aborted,
      })
    })
  })
}

function uniquePush(list, item) {
  if (item.path && !list.some(existing => samePath(existing.path, item.path))) list.push(item)
}

/**
 * Build the ordered interpreter candidates for this machine. Absolute paths are
 * checked for existence up front; bare commands are left to PATH lookup.
 */
function pythonCandidates(config, override) {
  const candidates = []
  const add = (value, source, { bare = false } = {}) => {
    if (!value || typeof value !== 'string') return
    const raw = value.trim()
    if (!raw) return
    if (!bare && !path.isAbsolute(raw)) {
      if (override || source === 'config' || source === 'ASF_PYTHON') {
        // An explicitly named command may live on PATH; keep it for spawn.
        uniquePush(candidates, { path: raw, source, bare: true })
      }
      return
    }
    if (raw.toLowerCase() === 'auto') return
    if (!bare && !existsSync(raw)) return
    uniquePush(candidates, { path: raw, source })
  }

  if (override) add(override, 'tool argument')
  else if (config?.python && String(config.python).trim() !== 'auto') add(String(config.python), 'plugin config')
  if (process.env.ASF_PYTHON) add(process.env.ASF_PYTHON, 'ASF_PYTHON')
  if (!override && config?.python && String(config.python).trim() !== 'auto') {
    // Config is authoritative; do not silently fall through to other interpreters.
    return candidates
  }
  if (process.env.ASF_PYTHON) return candidates

  const home = process.env.USERPROFILE || process.env.HOME || homedir()
  const exe = process.platform === 'win32' ? 'python.exe' : 'python3'
  // Look for a project virtual environment at the plugin directory and up to
  // four ancestors (the Forge repo, its parent checkout, and the workspace).
  const searched = new Set()
  for (let depth = 0; depth <= 4; depth++) {
    const root = path.resolve(PLUGIN_DIR, ...Array(depth).fill('..'))
    if (searched.has(root)) continue
    searched.add(root)
    for (const name of ['.asf-venv', '.venv', 'venv']) {
      const venv = path.join(root, name)
      add(path.join(venv, 'Scripts', 'python.exe'), 'project venv')
      add(path.join(venv, 'bin', 'python'), 'project venv')
      add(path.join(venv, 'bin', 'python3'), 'project venv')
    }
  }
  if (process.env.VIRTUAL_ENV) {
    add(path.join(process.env.VIRTUAL_ENV, 'Scripts', exe), 'VIRTUAL_ENV')
    add(path.join(process.env.VIRTUAL_ENV, 'bin', 'python'), 'VIRTUAL_ENV')
  }
  add(
    path.join(home, '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'python.exe'),
    'DSH bundled runtime',
  )
  add(
    path.join(home, '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'bin', 'python3'),
    'DSH bundled runtime',
  )
  uniquePush(candidates, { path: process.platform === 'win32' ? 'python' : 'python3', source: 'PATH', bare: true })
  uniquePush(candidates, { path: 'python3', source: 'PATH', bare: true })
  return candidates
}

async function probeInterpreter(candidate, signal) {
  const result = await runProcess(candidate.path, ['-c', PROBE_CODE], {
    timeoutMs: PROBE_TIMEOUT_MS,
    signal,
  })
  let info = null
  if (result.code === 0) {
    const lines = result.stdout.trim().split(/\r?\n/).filter(Boolean)
    for (let i = lines.length - 1; i >= 0; i--) {
      try {
        const parsed = JSON.parse(lines[i])
        if (parsed && parsed.executable && parsed.modules) { info = parsed; break }
      } catch { /* keep looking for the JSON line */ }
    }
  }
  const ok = Boolean(info)
  return {
    path: candidate.path,
    source: candidate.source,
    ok,
    executable: info?.executable ?? null,
    version: info?.version ?? null,
    modules: info?.modules ?? null,
    reason: ok ? null : result.timedOut
      ? 'timed out while probing'
      : (result.stderr.trim().split(/\r?\n/).pop() || `exit code ${result.code}`).slice(0, 240),
  }
}

/**
 * Resolve the first interpreter that can import Pillow (what route_media needs).
 * An explicit tool argument, plugin config or ASF_PYTHON is authoritative and
 * never silently replaced by another interpreter.
 */
async function resolvePython(config, override, signal) {
  const candidates = pythonCandidates(config, override)
  const attempted = []
  if (candidates.length === 0) {
    return { python: null, attempted, error: 'No Python interpreter candidate was found.' }
  }
  const explicit = candidates[0] && ['tool argument', 'plugin config', 'ASF_PYTHON'].includes(candidates[0].source)
  for (const candidate of candidates) {
    if (signal?.aborted) break
    const probe = await probeInterpreter(candidate, signal)
    attempted.push(probe)
    if (probe.ok && probe.modules?.PIL) {
      return { python: probe, source: probe.source, attempted }
    }
    if (explicit) {
      return {
        python: null,
        attempted,
        error: `The configured Python interpreter (${candidate.path}, from ${candidate.source}) is not usable for Agent Sprite Forge: ` +
          (probe.ok ? 'Pillow (PIL) is not installed in it.' : probe.reason) +
          ' Install the requirements (pip install -r requirements.txt) or point ASF_PYTHON / the plugin python config at a suitable interpreter.',
      }
    }
  }
  return {
    python: null,
    attempted,
    error: 'No Python interpreter with Pillow (PIL) was found. Create a virtual environment and install the Forge requirements: ' +
      'python -m venv .asf-venv && .asf-venv\\Scripts\\python.exe -m pip install -r requirements.txt ' +
      '(POSIX: .asf-venv/bin/python -m pip install -r requirements.txt).',
  }
}

function parseJsonLine(stdout) {
  const lines = String(stdout ?? '').trim().split(/\r?\n/).filter(Boolean)
  for (let i = lines.length - 1; i >= 0; i--) {
    const line = lines[i].trim()
    if (!line.startsWith('{')) continue
    try {
      return JSON.parse(line)
    } catch { /* not this line */ }
  }
  return null
}

function resolveProjectDir(args, exec, config) {
  const base = exec?.agent?.session?.header?.cwd || config?.defaultProjectDir || process.cwd()
  const requested = args?.project_dir && String(args.project_dir).trim() ? String(args.project_dir).trim() : '.'
  return path.resolve(base, requested)
}

function relativeToProject(value, projectDir) {
  const raw = String(value)
  if (!raw) return raw
  if (path.isAbsolute(raw)) return raw
  return path.resolve(projectDir, raw)
}

function resolveKeyframe(value, projectDir) {
  const raw = String(value)
  const at = raw.lastIndexOf('@')
  if (at > 0 && /^\d+(?:\.\d+)?$/.test(raw.slice(at + 1))) {
    return relativeToProject(raw.slice(0, at), projectDir) + raw.slice(at)
  }
  return raw
}

function defaultOutDir(projectDir, kind) {
  const stamp = new Date().toISOString().replace(/[-:T]/g, '').slice(0, 14)
  const parent = path.join(projectDir, '.forge', 'media')
  let candidate = path.join(parent, `${kind}-${stamp}`)
  for (let n = 2; existsSync(candidate); n++) candidate = path.join(parent, `${kind}-${stamp}-${n}`)
  return candidate
}

function displayValue(value) {
  return String(value ?? '')
}

function jsonText(payload) {
  return JSON.stringify(payload, null, 2)
}

function buildDoctorTool(config) {
  const { path: skillsDir, source: skillsSource } = resolveSkillsDir(config)
  const routeScript = path.join(skillsDir, 'generate2dmedia', 'scripts', 'route_media.py')
  const providersScript = path.join(skillsDir, 'generate2dmedia', 'scripts', 'media_providers.py')
  return {
    name: 'asf_doctor',
    description:
      'Check the Agent Sprite Forge toolchain for this machine: which Python interpreter will run the Forge skills, ' +
      'which Python packages are importable (Pillow, numpy, scipy, resvg_py), which image/video provider keys are configured ' +
      '(values are never shown), and which generation routes the current environment can take. ' +
      'Call this once per session before generating media or when a skill reports missing dependencies.',
    parameters: {
      type: 'object',
      properties: {
        python: {
          type: 'string',
          description: 'Optional interpreter path or command to check instead of the automatic selection (e.g. .asf-venv\\Scripts\\python.exe).',
        },
        project_dir: {
          type: 'string',
          description: 'Optional project directory; defaults to the current session working directory.',
        },
      },
      additionalProperties: false,
    },
    output: {
      schema: { type: 'string' },
      render(_args, value) {
        return [{ type: 'text', text: displayValue(value) }]
      },
    },
    timeoutMs: 90_000,
    async execute(args = {}, exec = {}) {
      const signal = exec?.signal
      const projectDir = resolveProjectDir(args, exec, config)
      const resolved = await resolvePython(config, args.python, signal)
      const skills = existsSync(skillsDir)
        ? existsSync(routeScript)
          ? ['codeart2d', 'generate2dmap', 'generate2dmedia', 'generate2dsprite', 'video2dsprite'].filter(name =>
              existsSync(path.join(skillsDir, name, 'SKILL.md')))
          : []
        : []

      const payload = {
        ok: false,
        plugin: {
          dir: PLUGIN_DIR,
          skills_dir: skillsDir,
          skills_dir_source: skillsSource,
          project_dir: projectDir,
          route_media: existsSync(routeScript) ? routeScript : null,
        },
      }

      if (resolved.attempted.length) {
        payload.python_candidates = resolved.attempted.map(item => ({
          path: item.path,
          source: item.source,
          usable: Boolean(item.ok && item.modules?.PIL),
          executable: item.executable,
          version: item.version,
          modules: item.modules,
          reason: item.reason,
        }))
      }

      if (!resolved.python) {
        payload.error = resolved.error
        payload.skills = skills
        return jsonText(payload)
      }

      const python = resolved.python
      payload.ok = true
      payload.python = {
        executable: python.executable || python.path,
        version: python.version,
        source: python.source,
        modules: python.modules,
        missing_optional: ['numpy', 'scipy', 'resvg_py'].filter(name => !python.modules?.[name]),
      }
      payload.skills = skills
      const notes = []
      if (!existsSync(routeScript)) {
        payload.ok = false
        payload.error =
          `The Forge skills are incomplete: route_media.py is missing under ${skillsDir}. ` +
          'Use a full Agent Sprite Forge checkout or set the plugin config skillsDir / ASF_SKILLS_DIR.'
        return jsonText(payload)
      }

      // 1. Provider readiness (API keys and models). Never print secret values.
      const list = await runProcess(python.executable, [providersScript, 'list'], {
        cwd: projectDir,
        timeoutMs: 30_000,
        signal,
      })
      const providerData = list.code === 0 ? parseJsonLine(list.stdout) : null
      if (providerData && Array.isArray(providerData.providers)) {
        const all = providerData.providers.map(item => ({
          provider: item.provider,
          label: item.label,
          configured: Boolean(item.configured),
          kinds: item.kinds,
          keyEnv: item.keyEnv,
        }))
        payload.providers = {
          configured: all.filter(item => item.configured).map(item => item.provider),
          all,
        }
        if (payload.providers.configured.length === 0) notes.push(PROVIDER_HINT)
      } else {
        payload.providers = { error: clampText(list.stderr.trim() || list.stdout.trim() || `media_providers.py exited ${list.code}`, 800) }
        notes.push('Could not read the provider list; the Forge scripts may be damaged or the Python runtime incomplete.')
      }

      // 2. Route resolution for image and video.
      payload.routes = {}
      for (const [kind, extra] of [['image', []], ['video', ['--references', '1']]]) {
        const route = await runProcess(python.executable, [routeScript, 'resolve', '--kind', kind, ...extra], {
          cwd: projectDir,
          timeoutMs: 30_000,
          signal,
        })
        const parsed = parseJsonLine(route.stdout)
        if (parsed) {
          const summary = { status: parsed.status }
          if (parsed.route) summary.route = parsed.route
          if (parsed.model) summary.model = parsed.model
          if (parsed.fallback) summary.fallback = parsed.fallback
          if (Array.isArray(parsed.available)) summary.available = parsed.available
          if (Array.isArray(parsed.skipped)) summary.skipped = parsed.skipped
          payload.routes[kind] = summary
        } else {
          payload.routes[kind] = {
            status: 'error',
            detail: clampText(route.stderr.trim() || route.stdout.trim() || `exit ${route.code}`, 500),
          }
        }
      }
      if (payload.routes.image?.status === 'no-route') notes.push(PROVIDER_HINT)
      if (notes.length) payload.notes = [...new Set(notes)]
      return jsonText(payload)
    },
  }
}

function mediaError(message, extra = {}) {
  return jsonText({ ok: false, error: message, ...extra })
}

function buildMediaTool(config) {
  const { path: skillsDir } = resolveSkillsDir(config)
  const routeScript = path.join(skillsDir, 'generate2dmedia', 'scripts', 'route_media.py')
  return {
    name: 'asf_media',
    description:
      'Generate one image or one image-to-video clip with Agent Sprite Forge (route_media.py), using the API keys and routes ' +
      'already configured on this machine. Writes the artifact, job record and ledger entry under <project_dir>/.forge/ and returns ' +
      'the route\'s JSON result (status, route, artifact path, sha256, estimateUsd, job, notes). ' +
      'Image args: prompt, optional reference image paths (max 8), size, transparent. ' +
      'Video args: prompt, reference (required first frame), optional last_frame, keyframes as PATH@SECONDS (max 4), duration 1-15, resolution. ' +
      'out_dir must not already exist; when omitted a fresh <project_dir>/.forge/media/<kind>-<timestamp> folder is chosen. ' +
      'Use dry_run to preview the chosen route without spending. Call asf_doctor first if a route or dependency is missing. ' +
      'For sprite, map or code-drawn workflows, load the matching Forge skill and follow its pipeline.',
    parameters: {
      type: 'object',
      properties: {
        kind: {
          type: 'string',
          enum: ['image', 'video'],
          description: 'What to generate. Defaults to image.',
        },
        prompt: {
          type: 'string',
          description: 'The generation prompt. Required. Non-ASCII prompts (e.g. Chinese) are supported.',
        },
        project_dir: {
          type: 'string',
          description: 'Project directory for outputs, ledger and relative paths. Defaults to the session working directory.',
        },
        out_dir: {
          type: 'string',
          description: 'Output folder that must not already exist. Relative paths resolve against project_dir; omitted picks a fresh folder under .forge/media/.',
        },
        route: {
          type: 'string',
          description: 'Route: auto (default), api, local, a provider route like api:openai or local:codex-cli, or a fal endpoint route.',
        },
        reference: {
          type: 'array',
          items: { type: 'string' },
          description: 'Image paths. Images: optional references (max 8). Video: exactly one first-frame reference is required.',
        },
        last_frame: {
          type: 'string',
          description: 'Video only: path to the last-frame image.',
        },
        keyframes: {
          type: 'array',
          items: { type: 'string' },
          description: 'Video only: up to 4 keyframes as PATH@SECONDS, e.g. "frames/pose2.png@2.5".',
        },
        size: {
          type: 'string',
          description: 'Image only: "auto" or WIDTHxHEIGHT, e.g. 1024x1024.',
        },
        transparent: {
          type: 'boolean',
          description: 'Image only: request a transparent background when the model supports it.',
        },
        duration: {
          type: 'integer',
          description: 'Video only: clip length in seconds, 1-15 (default 6).',
        },
        resolution: {
          type: 'string',
          enum: ['480p', '720p', '1080p'],
          description: 'Video only: output resolution (default 720p).',
        },
        tier: {
          type: 'string',
          enum: ['draft', 'standard', 'hero'],
          description: 'Model tier: draft, standard (default) or hero.',
        },
        model: {
          type: 'string',
          description: 'Optional provider model id override (or fal endpoint id).',
        },
        provider_option: {
          type: 'array',
          items: { type: 'string' },
          description: 'Provider-specific options as [PROVIDER:]KEY=VALUE entries, e.g. "seed=7".',
        },
        purpose: {
          type: 'string',
          description: 'Short note recorded in the job/ledger (max 200 characters), e.g. "hero idle master still".',
        },
        dry_run: {
          type: 'boolean',
          description: 'Plan and print the chosen route without calling an API or writing files.',
        },
        budget_usd: {
          type: 'number',
          description: 'Optional per-run budget cap in USD.',
        },
        max_calls: {
          type: 'integer',
          description: 'Optional cap on paid API calls or retries for this run.',
        },
        timeout: {
          type: 'integer',
          description: 'Optional per-call timeout in seconds forwarded to route_media.py.',
        },
      },
      required: ['prompt'],
      additionalProperties: false,
    },
    output: {
      schema: { type: 'string' },
      render(_args, value) {
        return [{ type: 'text', text: displayValue(value) }]
      },
    },
    timeoutMs: 900_000,
    async execute(rawArgs = {}, exec = {}) {
      const args = rawArgs && typeof rawArgs === 'object' ? rawArgs : {}
      const signal = exec?.signal
      const kind = args.kind === 'video' ? 'video' : args.kind === 'image' || args.kind == null ? 'image' : null
      if (!kind) return mediaError('kind must be "image" or "video".')
      const prompt = typeof args.prompt === 'string' ? args.prompt : ''
      if (!prompt.trim()) return mediaError('prompt is required and must be a non-empty string.')

      const projectDir = resolveProjectDir(args, exec, config)
      if (!existsSync(projectDir)) return mediaError(`project_dir does not exist: ${projectDir}`)
      if (!existsSync(routeScript)) {
        return mediaError(
          `The Forge skills are incomplete: route_media.py is missing under ${skillsDir}. ` +
          'Use a full Agent Sprite Forge checkout or set the plugin config skillsDir / ASF_SKILLS_DIR.',
        )
      }

      const references = Array.isArray(args.reference) ? args.reference.filter(item => typeof item === 'string' && item.trim()) : []
      const keyframes = Array.isArray(args.keyframes) ? args.keyframes.filter(item => typeof item === 'string' && item.trim()) : []
      const providerOptions = Array.isArray(args.provider_option)
        ? args.provider_option.filter(item => typeof item === 'string' && item.trim())
        : []

      const outDir = args.out_dir && String(args.out_dir).trim()
        ? relativeToProject(args.out_dir, projectDir)
        : defaultOutDir(projectDir, kind)
      if (existsSync(outDir) && !args.dry_run) {
        return mediaError(`out_dir already exists; choose a new out_dir: ${outDir}`, { out_dir: outDir })
      }

      const resolved = await resolvePython(config, undefined, signal)
      if (!resolved.python) {
        return mediaError(resolved.error, {
          attempted: resolved.attempted.map(item => ({ path: item.path, source: item.source, reason: item.reason })),
        })
      }

      const argv = [routeScript, kind, '--prompt-file', null, '--out-dir', outDir, '--project-dir', projectDir]
      const promptFile = path.join(
        tmpdir(),
        `asf-media-${process.pid}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}.txt`,
      )
      try {
        await writeFile(promptFile, prompt, 'utf8')
      } catch (error) {
        return mediaError(`Could not write a temporary prompt file: ${error?.message ?? error}`)
      }
      argv[argv.indexOf(null)] = promptFile

      if (args.route && String(args.route).trim()) argv.push('--route', String(args.route).trim())
      if (args.tier) argv.push('--tier', String(args.tier))
      if (args.model) argv.push('--model', String(args.model))
      if (args.purpose) argv.push('--purpose', String(args.purpose).slice(0, 200))
      if (args.budget_usd !== undefined && args.budget_usd !== null) argv.push('--budget-usd', String(args.budget_usd))
      if (args.max_calls !== undefined && args.max_calls !== null) argv.push('--max-calls', String(args.max_calls))
      if (args.timeout !== undefined && args.timeout !== null) argv.push('--timeout', String(args.timeout))
      if (args.dry_run) argv.push('--dry-run')
      for (const option of providerOptions) argv.push('--provider-option', option)

      if (kind === 'image') {
        for (const reference of references) argv.push('--reference', relativeToProject(reference, projectDir))
        if (args.size) argv.push('--size', String(args.size))
        if (args.transparent) argv.push('--transparent')
        if (args.last_frame || keyframes.length || args.duration !== undefined || args.resolution !== undefined) {
          await unlink(promptFile).catch(() => {})
          return mediaError('last_frame, keyframes, duration and resolution are video-only options. Use size/transparent for images.')
        }
      } else {
        if (references.length !== 1) {
          await unlink(promptFile).catch(() => {})
          return mediaError('Video generation needs exactly one reference image: the first frame (reference: ["path/to/frame.png"]).')
        }
        if (args.size || args.transparent) {
          await unlink(promptFile).catch(() => {})
          return mediaError('size and transparent are image-only options; use resolution/duration for video.')
        }
        argv.push('--reference', relativeToProject(references[0], projectDir))
        if (args.last_frame) argv.push('--last-frame', relativeToProject(args.last_frame, projectDir))
        for (const frame of keyframes) argv.push('--keyframe', resolveKeyframe(frame, projectDir))
        if (args.duration !== undefined && args.duration !== null) argv.push('--duration', String(args.duration))
        if (args.resolution) argv.push('--resolution', String(args.resolution))
      }

      let run
      try {
        run = await runProcess(resolved.python.executable || resolved.python.path, argv, {
          cwd: projectDir,
          timeoutMs: PROCESS_TIMEOUT_MS,
          signal,
        })
      } finally {
        await unlink(promptFile).catch(() => {})
      }

      const parsed = parseJsonLine(run.stdout)
      const stderr = clampText(run.stderr.trim(), 4000)
      const payload = {
        ok: run.code === 0,
        exitCode: run.code,
        python: resolved.python.executable || resolved.python.path,
        outDir,
      }
      if (run.timedOut) payload.error = 'route_media.py timed out and was stopped.'
      else if (run.aborted) payload.error = 'cancelled.'
      else if (run.code !== 0) {
        payload.error = stderr || clampText(run.stdout.trim(), 2000) || `route_media.py exited with code ${run.code}.`
        if (run.code === 3 || parsed?.status === 'no-route') {
          payload.fallback = parsed?.fallback || 'codeart2d'
          payload.hint = PROVIDER_HINT
        }
      }
      if (parsed) payload.result = parsed
      else if (run.stdout.trim()) payload.stdout = clampText(run.stdout.trim(), 6000)
      if (run.code === 0 && stderr) payload.notes = stderr
      if (run.code === 0 && payload.result?.artifact) payload.artifact = payload.result.artifact
      return jsonText(payload)
    },
  }
}

export const inject = ['tools']

export function apply(ctx, config = {}) {
  const { path: skillsDir } = resolveSkillsDir(config)
  const register = tool => {
    const off = ctx.tools.register(tool)
    return typeof off === 'function' ? off : () => {}
  }
  const mount = tool => {
    const disposer = register(tool)
    if (typeof ctx.effect === 'function') ctx.effect(() => disposer)
    return disposer
  }
  mount(buildDoctorTool(config))
  mount(buildMediaTool(config))

  const mountSkills = scope => {
    const dispose = registerForgeSkills(scope, skillsDir)
    if (typeof dispose === 'function' && typeof scope.effect === 'function') {
      scope.effect(() => dispose)
    }
  }
  if (typeof ctx.inject === 'function') {
    // `skills` is optional so the bundle still loads in compositions without it.
    ctx.inject(['skills'], mountSkills)
  } else {
    mountSkills(ctx)
  }
}

export const __test__ = {
  parseJsonLine,
  resolveKeyframe,
  pythonCandidates,
  resolveSkillsDir,
}
