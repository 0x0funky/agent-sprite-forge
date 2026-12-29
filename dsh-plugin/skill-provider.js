/**
 * Skill contribution for the Agent Sprite Forge DSH bundle.
 *
 * The Forge skills are read from the Agent Sprite Forge checkout's `skills/`
 * directory (or a `skillsDir` given by the plugin). Registering them through a
 * dedicated `ctx.skills` provider (rather than an absolute `customSkillDirs`
 * path on the host filesystem provider) keeps the skills visible even when the
 * desktop app treats the local execution host as the agent's only machine — in
 * that mode the stock filesystem provider skips host-installed custom roots
 * entirely, but a provider's directory resource base tagged with the lookup
 * host is accepted.
 */
import { readFile, readdir } from 'node:fs/promises'
import path from 'node:path'

export const PROVIDER_NAME = 'agent-sprite-forge'
/** Same precedence bucket as custom skill directories. */
export const SKILL_RANK = 300
const SKILL_NAME = /^[a-z0-9]+(?:-[a-z0-9]+)*$/

function unquote(value) {
  const text = String(value ?? '').trim()
  if (text.length >= 2 && text.startsWith("'") && text.endsWith("'")) {
    return text.slice(1, -1).replace(/''/g, "'")
  }
  if (text.length >= 2 && text.startsWith('"') && text.endsWith('"')) {
    try { return JSON.parse(text) } catch { return text.slice(1, -1) }
  }
  return text
}

function boolField(data, key) {
  if (!(key in data)) return undefined
  const value = data[key]
  if (typeof value === 'boolean') return value
  if (value === 1 || value === '1') return true
  if (value === 0 || value === '0') return false
  const normalized = String(value).trim().toLowerCase()
  if (['true', 'yes', 'on'].includes(normalized)) return true
  if (['false', 'no', 'off'].includes(normalized)) return false
  return undefined
}

/**
 * Parse the flat YAML frontmatter used by Forge SKILL.md files. Supports
 * `name`, `description`, `whenToUse`, `disable-model-invocation`,
 * `user-invocable` and simple `metadata` scalar keys. Returns undefined when
 * the file has no frontmatter or lacks the required `name`/`description`.
 */
export function parseSkillMarkdown(raw) {
  const text = String(raw ?? '').replace(/^\uFEFF/, '')
  const firstLineEnd = text.indexOf('\n')
  if (firstLineEnd < 0) return undefined
  if (text.slice(0, firstLineEnd).replace(/\r$/, '') !== '---') return undefined
  let lineStart = firstLineEnd + 1
  let bodyStart
  let yaml = ''
  while (lineStart <= text.length) {
    const nextNewline = text.indexOf('\n', lineStart)
    const lineEnd = nextNewline < 0 ? text.length : nextNewline
    const line = text.slice(lineStart, lineEnd).replace(/\r$/, '')
    if (line === '---') {
      bodyStart = nextNewline < 0 ? text.length : nextNewline + 1
      break
    }
    if (nextNewline < 0) return undefined
    yaml += line + '\n'
    lineStart = nextNewline + 1
  }
  if (bodyStart === undefined) return undefined

  const data = {}
  let inMetadata = false
  for (const line of yaml.split(/\r?\n/)) {
    if (!line.trim() || line.trimStart().startsWith('#')) continue
    if (inMetadata && /^\s+/.test(line)) {
      const nested = line.trim().match(/^([A-Za-z0-9_-]+):\s*(.*)$/)
      if (nested) {
        if (!data.metadata) data.metadata = {}
        data.metadata[nested[1]] = unquote(nested[2])
      }
      continue
    }
    inMetadata = false
    const match = line.match(/^([A-Za-z0-9_-]+):\s*(.*)$/)
    if (!match) continue
    const [, key, rawValue] = match
    if (key === 'metadata') {
      inMetadata = true
      continue
    }
    data[key] = unquote(rawValue)
  }

  const name = typeof data.name === 'string' ? data.name.trim() : ''
  const description = typeof data.description === 'string' ? data.description.trim() : ''
  if (!name || !description || !SKILL_NAME.test(name)) return undefined
  const whenToUse = typeof data.whenToUse === 'string' && data.whenToUse.trim() ? data.whenToUse.trim() : undefined
  const disableModelInvocation = boolField(data, 'disable-model-invocation')
  const userInvocable = boolField(data, 'user-invocable')
  return {
    name,
    description,
    ...(whenToUse ? { whenToUse } : {}),
    invocation: {
      modelInvocable: disableModelInvocation !== true,
      userInvocable: userInvocable !== false,
    },
    ...(data.metadata && Object.keys(data.metadata).length ? { metadata: data.metadata } : {}),
    content: text.slice(bodyStart).trim(),
  }
}

function resourceBase(dir, host) {
  return host === undefined
    ? { kind: 'directory', path: dir }
    : { kind: 'directory', path: dir, host }
}

async function loadSkills(skillsDir, signal) {
  signal?.throwIfAborted()
  let entries
  try {
    entries = await readdir(skillsDir, { withFileTypes: true })
  } catch {
    return []
  }
  const skills = []
  for (const entry of entries) {
    if (!entry.isDirectory()) continue
    const dir = path.join(skillsDir, entry.name)
    const file = path.join(dir, 'SKILL.md')
    let raw
    try {
      raw = await readFile(file, { encoding: 'utf8', signal })
    } catch (error) {
      if (signal?.aborted) throw error
      continue
    }
    const parsed = parseSkillMarkdown(raw)
    if (!parsed) continue
    skills.push({ ...parsed, dir, file })
  }
  skills.sort((a, b) => a.name.localeCompare(b.name))
  return skills
}

/**
 * Build a SkillProvider over a directory of `<name>/SKILL.md` folders.
 * Directory resource bases carry the lookup host so the desktop skill tool's
 * `hostIsOnlyMachine` usability filter accepts them.
 */
export function createForgeSkillProvider(skillsDir) {
  return {
    name: PROVIDER_NAME,
    async list(options = {}) {
      options.signal?.throwIfAborted()
      const skills = await loadSkills(skillsDir, options.signal)
      options.signal?.throwIfAborted()
      return skills.map(skill => ({
        name: skill.name,
        description: skill.description,
        ...(skill.whenToUse ? { whenToUse: skill.whenToUse } : {}),
        invocation: skill.invocation,
        source: 'custom',
        provider: PROVIDER_NAME,
        rank: SKILL_RANK,
        locator: { dir: skill.dir, file: skill.file },
        resourceBase: resourceBase(skill.dir, options.host),
        path: skill.file,
        ...(skill.metadata ? { metadata: skill.metadata } : {}),
      }))
    },
    async get(candidate, options = {}) {
      const dir = candidate?.locator?.dir
      const file = candidate?.locator?.file
      if (!dir || !file) return undefined
      let raw
      try {
        raw = await readFile(file, { encoding: 'utf8', signal: options.signal })
      } catch (error) {
        if (options.signal?.aborted) throw error
        return undefined
      }
      const parsed = parseSkillMarkdown(raw)
      if (!parsed) return undefined
      return {
        name: parsed.name,
        description: parsed.description,
        ...(parsed.whenToUse ? { whenToUse: parsed.whenToUse } : {}),
        invocation: parsed.invocation,
        source: 'custom',
        provider: PROVIDER_NAME,
        resourceBase: resourceBase(dir, options.host),
        path: file,
        ...(parsed.metadata ? { metadata: parsed.metadata } : {}),
        content: parsed.content,
      }
    },
  }
}

/**
 * Register the Forge skills on a Cordis context carrying the `skills` service.
 * Returns the disposer from `skills.registerProvider`, or null when the service
 * is unavailable.
 */
export function registerForgeSkills(ctx, skillsDir) {
  const skills = ctx?.skills ?? ctx?.get?.('skills')
  if (!skills || typeof skills.registerProvider !== 'function') return null
  const provider = createForgeSkillProvider(skillsDir)
  return skills.registerProvider(() => provider)
}
