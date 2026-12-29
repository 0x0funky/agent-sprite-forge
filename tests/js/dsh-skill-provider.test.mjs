// Run with any Node.js 20+ interpreter, e.g.:
//   node --test tests/js/dsh-skill-provider.test.mjs
// In a DSH-only environment Electron's Node works:
//   ELECTRON_RUN_AS_NODE=1 "<path to DeepSeek Harness>" --test tests/js/dsh-skill-provider.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  createForgeSkillProvider,
  parseSkillMarkdown,
  registerForgeSkills,
  PROVIDER_NAME,
} from '../../dsh-plugin/skill-provider.js'
import { apply, __test__ } from '../../dsh-plugin/index.js'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(HERE, '..', '..')
const SKILLS = path.join(ROOT, 'skills')
const { resolveSkillsDir } = __test__

test('lists all five Forge skills from the repository checkout', async () => {
  const provider = createForgeSkillProvider(SKILLS)
  const candidates = await provider.list({ cwd: ROOT })
  assert.equal(provider.name, PROVIDER_NAME)
  assert.deepEqual(
    candidates.map(candidate => candidate.name).sort(),
    ['codeart2d', 'generate2dmap', 'generate2dmedia', 'generate2dsprite', 'video2dsprite'],
  )
  for (const candidate of candidates) {
    assert.ok(candidate.description.length > 20, candidate.name)
    assert.ok(candidate.locator?.dir?.startsWith(SKILLS), candidate.name)
    assert.equal(candidate.provider, PROVIDER_NAME)
    assert.equal(candidate.invocation.modelInvocable, true)
    assert.equal(candidate.invocation.userInvocable, true)
  }
})

test('directory resource bases adopt the lookup host for host-only-machine usability', async () => {
  const provider = createForgeSkillProvider(SKILLS)
  const local = await provider.list({})
  assert.deepEqual(local[0].resourceBase, { kind: 'directory', path: local[0].locator.dir })

  const hosted = await provider.list({ cwd: ROOT, host: 'local', hostIsOnlyMachine: true })
  for (const candidate of hosted) {
    assert.deepEqual(candidate.resourceBase, {
      kind: 'directory',
      path: candidate.locator.dir,
      host: 'local',
    })
  }
  const loaded = await provider.get(hosted[0], { host: 'local', hostIsOnlyMachine: true })
  assert.equal(loaded.resourceBase.host, 'local')
  assert.equal(loaded.provider, PROVIDER_NAME)
})

test('get returns the markdown body without frontmatter', async () => {
  const provider = createForgeSkillProvider(SKILLS)
  const [candidate] = (await provider.list({})).filter(item => item.name === 'generate2dsprite')
  assert.ok(candidate, 'generate2dsprite candidate exists')
  const loaded = await provider.get(candidate, {})
  assert.match(loaded.content, /^# Generate 2D Sprite/)
  assert.ok(!loaded.content.startsWith('---'))
  assert.equal(loaded.name, 'generate2dsprite')
  assert.equal(await provider.get({ locator: { dir: SKILLS, file: path.join(SKILLS, 'missing.md') } }), undefined)
})

test('parseSkillMarkdown validates required fields and invocation flags', () => {
  const ok = parseSkillMarkdown([
    '---',
    'name: sample-skill',
    'description: "A sample: with colon"',
    'whenToUse: When testing',
    'disable-model-invocation: true',
    'user-invocable: false',
    'metadata:',
    '  author: forge',
    '---',
    '',
    '  # Body',
    '',
  ].join('\n'))
  assert.equal(ok.name, 'sample-skill')
  assert.equal(ok.description, 'A sample: with colon')
  assert.equal(ok.whenToUse, 'When testing')
  assert.deepEqual(ok.invocation, { modelInvocable: false, userInvocable: false })
  assert.deepEqual(ok.metadata, { author: 'forge' })
  assert.equal(ok.content, '# Body')

  assert.equal(parseSkillMarkdown('# No frontmatter'), undefined)
  assert.equal(parseSkillMarkdown('---\nname: Bad_Name\ndescription: x\n---\nbody'), undefined)
  assert.equal(parseSkillMarkdown('---\nname: ok\ndescription: \n---\nbody'), undefined)
  assert.equal(parseSkillMarkdown('---\nname: ok\n---\nbody'), undefined)
})

test('apply mounts both tools and the skill provider', async () => {
  const tools = []
  const providers = []
  const disposers = []
  const ctx = {
    tools: {
      register(tool) {
        tools.push(tool)
        return () => {}
      },
    },
    skills: {
      registerProvider(factory) {
        const provider = factory({ signal: new AbortController().signal, invalidate() {} })
        providers.push(provider)
        return () => {}
      },
    },
    inject(services, callback) {
      assert.deepEqual(services, ['skills'])
      callback(ctx)
    },
    effect(factory) {
      disposers.push(factory())
    },
    get(name) {
      return name === 'skills' ? ctx.skills : undefined
    },
  }
  apply(ctx, { skillsDir: SKILLS })
  assert.deepEqual(tools.map(tool => tool.name).sort(), ['asf_doctor', 'asf_media'])
  assert.equal(providers.length, 1)
  assert.equal(providers[0].name, PROVIDER_NAME)
  assert.equal((await providers[0].list({})).length, 5)
  assert.ok(disposers.some(item => typeof item === 'function'))
})

test('resolveSkillsDir defaults to the repository checkout and honors explicit overrides', async () => {
  assert.deepEqual(resolveSkillsDir({}), { path: SKILLS, source: 'repository checkout' })
  assert.deepEqual(resolveSkillsDir({ skillsDir: SKILLS }), { path: SKILLS, source: 'plugin config' })

  const missing = path.join(ROOT, 'no-such-skills')
  assert.deepEqual(resolveSkillsDir({ skillsDir: missing }), { path: missing, source: 'plugin config' })

  const temp = await fs.mkdtemp(path.join(process.env.TEMP || process.env.TMPDIR || '/tmp', 'asf-skills-'))
  const previous = process.env.ASF_SKILLS_DIR
  try {
    const moved = path.join(temp, 'skills')
    await fs.cp(SKILLS, moved, { recursive: true })
    process.env.ASF_SKILLS_DIR = moved
    assert.deepEqual(resolveSkillsDir({}), { path: moved, source: 'ASF_SKILLS_DIR' })
    // An explicit plugin option wins over the environment.
    assert.deepEqual(resolveSkillsDir({ skillsDir: SKILLS }), { path: SKILLS, source: 'plugin config' })
  } finally {
    if (previous === undefined) delete process.env.ASF_SKILLS_DIR
    else process.env.ASF_SKILLS_DIR = previous
    await fs.rm(temp, { recursive: true, force: true })
  }
})

test('apply honors a configured skillsDir with a different skill set', async () => {
  const temp = await fs.mkdtemp(path.join(process.env.TEMP || process.env.TMPDIR || '/tmp', 'asf-skills-'))
  try {
    const root = path.join(temp, 'checkout')
    const skillDir = path.join(root, 'skills', 'sample-skill')
    await fs.mkdir(skillDir, { recursive: true })
    await fs.writeFile(
      path.join(skillDir, 'SKILL.md'),
      '---\nname: sample-skill\ndescription: A sample skill for testing the configured skills directory.\n---\n\n# Sample\n',
      'utf8',
    )
    const providers = []
    const ctx = {
      tools: { register: () => () => {} },
      skills: {
        registerProvider(factory) {
          providers.push(factory({ signal: new AbortController().signal, invalidate() {} }))
          return () => {}
        },
      },
      inject(_services, callback) { callback(ctx) },
      effect() {},
    }
    apply(ctx, { skillsDir: path.join(root, 'skills') })
    assert.equal(providers.length, 1)
    const listed = await providers[0].list({})
    assert.deepEqual(listed.map(item => item.name), ['sample-skill'])
    assert.ok(listed[0].locator.file.startsWith(path.join(root, 'skills')))
  } finally {
    await fs.rm(temp, { recursive: true, force: true })
  }
})

test('a relocated skills directory stays discoverable', async () => {
  const temp = await fs.mkdtemp(path.join(process.env.TEMP || process.env.TMPDIR || '/tmp', 'asf-skills-'))
  try {
    const moved = path.join(temp, 'skills')
    await fs.cp(SKILLS, moved, { recursive: true })
    const provider = createForgeSkillProvider(moved)
    const candidates = await provider.list({ host: 'local', hostIsOnlyMachine: true })
    assert.equal(candidates.length, 5)
    assert.ok(candidates.every(candidate => candidate.locator.file.startsWith(moved)))
    const loaded = await provider.get(candidates[0], { host: 'local' })
    assert.ok(loaded.content.length > 100)
  } finally {
    await fs.rm(temp, { recursive: true, force: true })
  }
})

test('registerForgeSkills tolerates a context without the skills service', () => {
  assert.equal(registerForgeSkills({}, SKILLS), null)
  assert.equal(registerForgeSkills(null, SKILLS), null)
})
