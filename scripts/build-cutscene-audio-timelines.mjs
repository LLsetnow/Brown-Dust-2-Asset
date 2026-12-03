/**
 * Build ModPreview-readable skill audio timelines from exported visual scenes
 * and extracted source FMOD timelines.
 *
 * Usage:
 *   node scripts/build-cutscene-audio-timelines.mjs 003502:1 003694:1 067592:1 067804:1
 *   node scripts/build-cutscene-audio-timelines.mjs --fix-stopmode 004302:3 021291:3 061492:3
 */
import { createHash } from 'node:crypto'
import { access, mkdir, readFile, writeFile } from 'node:fs/promises'

const root = new URL('../', import.meta.url)
const STOP_MODES = ['fadeout', 'immediate', 'none']

function skillTimelineKey(scene) {
  return JSON.stringify([
    scene.duration,
    scene.tracks.map(track => [
      scene.nodes[track.node]?.path,
      track.trackIndex ?? 0,
      track.clips.map(clip => [clip.name, clip.start, clip.duration, clip.clipIn, clip.speed]),
    ]),
  ])
}

function validSkillAudioTimeline(data) {
  return !!data && data.schemaVersion === 1 && /^\d+$/.test(data.cutsceneId) &&
    /^[a-f0-9]{64}$/.test(data.visualSignature) &&
    Number.isFinite(data.duration) && data.duration > 0 && Array.isArray(data.clips) &&
    new Set(data.clips.map(c => c?.id)).size === data.clips.length &&
    data.clips.every(c =>
      c && typeof c.id === 'string' && typeof c.event === 'string' &&
      ['voice', 'sfx'].includes(c.kind) && ['none', 'immediate', 'fadeout'].includes(c.stopMode) &&
      [c.start, c.duration, c.offset, c.speed, c.volume].every(Number.isFinite) &&
      c.start >= 0 && c.duration > 0 && c.offset >= 0 && c.speed > 0 && c.volume >= 0 &&
      [c.fadeIn, c.fadeOut].every(v => v === undefined || (Number.isFinite(v) && v >= 0)) &&
      c.files && Object.entries(c.files).every(([language, files]) =>
        ['sfx', 'ja-JP', 'ko-KR'].includes(language) && Array.isArray(files) &&
        files.every(file => typeof file === 'string' && (
          language === 'sfx'
            ? /^sfx\/[\w-]+\.wav$/.test(file)
            : new RegExp(`^${language}/[0-9]+/[A-Za-z0-9_ -]+\\.wav$`).test(file)
        )),
      ),
    )
}

async function exists(relPath) {
  try {
    await access(new URL(relPath, root))
    return true
  } catch {
    return false
  }
}

async function readJson(relPath) {
  return JSON.parse(await readFile(new URL(relPath, root), 'utf8'))
}

function formatGuid(guid) {
  return [1, 2, 3, 4]
    .map(n => (guid['Data' + n] >>> 0).toString(16).padStart(8, '0'))
    .join('-')
}

const args = process.argv.slice(2).filter(arg => arg !== '--fix-stopmode')
if (!args.length) {
  console.error('Usage: node scripts/build-cutscene-audio-timelines.mjs <ID:REVISION> [...]')
  process.exit(1)
}

const targets = args.map(arg => {
  const m = /^(\d{6}):([1-9]\d*)$/.exec(arg)
  if (!m) throw new Error(`Invalid target ${arg}; expected ID:REVISION`)
  return { id: m[1], revision: Number(m[2]) }
})

const indexPath = 'audio/cutscene/index.json'
const index = await readJson(indexPath)
index.officialTimelines ??= {}

await mkdir(new URL('audio/cutscene/timelines/spine-4.2/', root), { recursive: true })

for (const { id, revision } of targets) {
  const scenePath = `spine/cutscenes/timelines/${id}.r${revision}.json`
  const sourcePath = `audio/cutscene/timelines/source/${id}.json`
  const [scene, source] = await Promise.all([readJson(scenePath), readJson(sourcePath)])
  const timeline = source.timelines.find(t => t.name === `Char${id}`)
  if (!timeline) throw new Error(`${id}: Char${id} not found in ${sourcePath}`)

  let missingJa = 0
  let missingKo = 0
  const clips = []
  for (let i = 0; i < timeline.clips.length; i++) {
    const c = timeline.clips[i]
    const resolved = c.resolved
    if (!resolved || resolved.result) {
      throw new Error(`${id}: unresolved FMOD clip ${i} (${c.display})`)
    }
    const stopMode = STOP_MODES[c.stopType]
    if (!stopMode) throw new Error(`${id}: unexpected FMOD stopType ${c.stopType}`)
    const key = formatGuid(c.guid)
    const files = {}
    if (c.kind === 'sfx') {
      const eventLeaf = resolved.event.split('/').pop()
      const sfxRel = `sfx/${eventLeaf}.wav`
      if (!await exists(`audio/cutscene/${sfxRel}`)) {
        throw new Error(`${id}: missing SFX file audio/cutscene/${sfxRel}`)
      }
      files.sfx = [sfxRel]
    } else if (c.kind === 'voice') {
      const samples = resolved.samples ?? []
      if (!samples.length) throw new Error(`${id}: missing programmer samples for ${resolved.event}`)
      for (const lang of ['ja-JP', 'ko-KR']) {
        const found = []
        for (const sample of samples) {
          const leaf = sample.split('/').pop()
          const rel = `${lang}/${id}/${leaf}.wav`
          if (await exists(`audio/cutscene/${rel}`)) found.push(rel)
        }
        files[lang] = found
        if (!found.length) {
          if (lang === 'ja-JP') missingJa++
          else missingKo++
        }
      }
    } else {
      throw new Error(`${id}: unknown clip kind ${c.kind}`)
    }

    clips.push({
      id: `${key}-${i}`,
      event: resolved.event,
      kind: c.kind,
      start: c.start,
      duration: c.duration,
      offset: c.clipIn,
      speed: c.speed,
      volume: c.volume,
      stopMode,
      fadeIn: Math.max(0, c.easeIn ?? 0, c.blendIn ?? 0),
      fadeOut: Math.max(0, c.easeOut ?? 0, c.blendOut ?? 0),
      files,
    })
  }

  const visualSignature = createHash('sha256').update(skillTimelineKey(scene)).digest('hex')
  const manifest = {
    schemaVersion: 1,
    cutsceneId: id,
    visualSignature,
    duration: scene.duration,
    sourceTimeline: timeline.name,
    clips,
  }
  if (!validSkillAudioTimeline(manifest)) {
    throw new Error(`${id}: generated audio timeline failed validSkillAudioTimeline check`)
  }

  const body = JSON.stringify(manifest, null, 2) + '\n'
  await writeFile(new URL(`audio/cutscene/timelines/${id}.json`, root), body, 'utf8')
  await writeFile(new URL(`audio/cutscene/timelines/spine-4.2/${id}.json`, root), body, 'utf8')

  index.officialTimelines[id] = {
    file: `timelines/spine-4.2/${id}.json`,
    sourceTimeline: timeline.name,
    bundleHash: source.bundleHash,
    clips: clips.length,
    missingJapanese: missingJa,
    missingKorean: missingKo,
  }

  const perf = index.performances.find(p => p.cutsceneId === id)
  const perfRow = {
    cutsceneId: id,
    timeline: timeline.name,
    clips: clips.length,
    sfx: clips.filter(c => c.kind === 'sfx').length,
    voices: clips.filter(c => c.kind === 'voice').length,
    missingJapanese: missingJa,
    missingKorean: missingKo,
  }
  if (perf) Object.assign(perf, perfRow)
  else index.performances.push(perfRow)

  console.log(JSON.stringify({
    id,
    revision,
    visualSignature,
    clips: clips.length,
    stopModes: clips.map(c => c.stopMode),
    missingJapanese: missingJa,
    missingKorean: missingKo,
  }))
}

index.counts.officialTimelines = Object.keys(index.officialTimelines).length
index.counts.performances = index.performances.length
index.counts.timelineClips = index.performances.reduce((n, p) => n + p.clips, 0)
index.generatedAt = new Date().toISOString()

await writeFile(new URL(indexPath, root), JSON.stringify(index, null, 2) + '\n', 'utf8')
