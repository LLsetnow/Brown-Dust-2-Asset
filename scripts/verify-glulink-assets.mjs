#!/usr/bin/env node
/**
 * Verify all GluLink (格鲁铃) indexes, referenced media/Spine/OGG files,
 * zero local-path leakage, and catalog-manifest compatibility in Brown-Dust-2-Asset.
 *
 * Usage:
 *   node scripts/verify-glulink-assets.mjs [assetRoot]
 */

import { createHash } from 'node:crypto'
import { openSync, readFileSync, readSync, closeSync, statSync, existsSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const REQUIRED_LOCALES = ['ko-KR', 'zh-CN', 'zh-TW', 'en-US', 'ja-JP']
const REQUIRED_VOICES = ['ja-JP', 'ko-KR']
const FORBIDDEN_PATH_RE = /(?:[A-Za-z]:\\|\/Users\/|\/home\/|Users\\|Codex\\|Gamfs_)/i

const defaultRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const root = resolve(process.argv[2] || defaultRoot)

const errors = []
const warnings = []

function fail(msg) {
  errors.push(msg)
}

function warn(msg) {
  warnings.push(msg)
}

function assertRepoRelPath(rel, ctx) {
  if (typeof rel !== 'string' || !rel) {
    fail(`${ctx}: empty or non-string path`)
    return false
  }
  if (rel.includes('\\') || rel.startsWith('/') || rel.includes('..') || /^[A-Za-z]:/.test(rel)) {
    fail(`${ctx}: non-normalized or unsafe path "${rel}"`)
    return false
  }
  const abs = resolve(root, rel)
  if (!existsSync(abs)) {
    fail(`${ctx}: missing file "${rel}"`)
    return false
  }
  if (statSync(abs).size <= 0) {
    fail(`${ctx}: empty file "${rel}"`)
    return false
  }
  return true
}

function readJsonChecked(rel, ctx) {
  if (!assertRepoRelPath(rel, ctx)) return null
  const raw = readFileSync(resolve(root, rel), 'utf8')
  const leak = FORBIDDEN_PATH_RE.exec(raw)
  if (leak) {
    fail(`${ctx} (${rel}): forbidden local path token "${leak[0]}"`)
  }
  try {
    return JSON.parse(raw)
  } catch (err) {
    fail(`${ctx} (${rel}): invalid JSON: ${err.message}`)
    return null
  }
}

function hasOggHeader(rel) {
  const fd = openSync(resolve(root, rel), 'r')
  try {
    const buf = Buffer.alloc(4)
    const n = readSync(fd, buf, 0, 4, 0)
    return n === 4 && buf.toString('ascii') === 'OggS'
  } finally {
    closeSync(fd)
  }
}

const glulinkIndex = readJsonChecked('glulink/index.json', 'glulink index')
const audioIndex = readJsonChecked('audio/glulink/index.json', 'audio glulink index')
const modpreview = readJsonChecked('modpreview.json', 'modpreview.json')
const manifest = readJsonChecked('catalog-manifest.json', 'catalog-manifest.json')

if (modpreview) {
  if (modpreview.glulink?.index !== 'glulink/index.json') {
    fail(`modpreview.json: glulink.index should be "glulink/index.json", got ${JSON.stringify(modpreview.glulink?.index)}`)
  }
  if (modpreview.glulink?.audioIndex !== 'audio/glulink/index.json') {
    fail(`modpreview.json: glulink.audioIndex should be "audio/glulink/index.json", got ${JSON.stringify(modpreview.glulink?.audioIndex)}`)
  }
}

if (manifest && Array.isArray(manifest.files)) {
  const badGlulinkEntries = manifest.files.filter(f => typeof f.path === 'string' && f.path.startsWith('glulink/'))
  if (badGlulinkEntries.length > 0) {
    fail(`catalog-manifest.json: must not list glulink/* paths (breaks legacy BD2ModManager whitelist): ${badGlulinkEntries.map(f => f.path).join(', ')}`)
  }
  const audioEntry = manifest.files.find(f => f.path === 'audio/glulink/index.json')
  if (!audioEntry) {
    fail('catalog-manifest.json: missing entry for "audio/glulink/index.json"')
  } else if (existsSync(resolve(root, 'audio/glulink/index.json'))) {
    const actualSha = createHash('sha256')
      .update(readFileSync(resolve(root, 'audio/glulink/index.json')))
      .digest('hex')
    if (audioEntry.sha256 !== actualSha) {
      fail(`catalog-manifest.json: sha256 mismatch for audio/glulink/index.json (manifest=${audioEntry.sha256}, actual=${actualSha})`)
    }
  }
}

const seenIds = new Set()
const summary = []

if (glulinkIndex && Array.isArray(glulinkIndex.profiles)) {
  if (glulinkIndex.profiles.length === 0) {
    fail('glulink/index.json: profiles array is empty')
  }
  for (const profile of glulinkIndex.profiles) {
    const pid = profile.id
    const ctx = `profile ${pid}`
    if (!Number.isInteger(pid) || pid <= 0) {
      fail(`${ctx}: id must be a positive integer`)
      continue
    }
    if (seenIds.has(pid)) {
      fail(`${ctx}: duplicate profile id`)
    }
    seenIds.add(pid)

    if (typeof profile.costumeId !== 'string' || !/^\d{6}$/.test(profile.costumeId)) {
      warn(`${ctx}: costumeId "${profile.costumeId}" is not a 6-digit zero-padded string`)
    }

    const files = profile.files || {}
    const route = readJsonChecked(files.route, `${ctx} route`)
    const timelineVisual = readJsonChecked(files.timelineVisual, `${ctx} timelineVisual`)
    const animCurves = readJsonChecked(files.animationCurves, `${ctx} animationCurves`)
    const audio = readJsonChecked(files.audio, `${ctx} audio`)
    const catalog = readJsonChecked(files.catalog, `${ctx} catalog`)

    for (const locale of REQUIRED_LOCALES) {
      const textRel = files.text?.[locale]
      const textJson = readJsonChecked(textRel, `${ctx} text[${locale}]`)
      if (textJson && textJson.profileId !== pid) {
        fail(`${ctx} text[${locale}]: profileId mismatch (${textJson.profileId} != ${pid})`)
      }
      if (!profile.name?.[locale]) {
        fail(`${ctx}: missing localized profile name for ${locale}`)
      }
    }

    let mediaChecked = 0
    let spineChecked = 0
    if (route) {
      if (route.profileId !== pid) {
        fail(`${ctx} route.json: profileId mismatch (${route.profileId} != ${pid})`)
      }
      const assets = route.assets || {}
      for (const bucket of ['backgroundMedia', 'faceMedia', 'specialMedia', 'uiMedia']) {
        const entries = assets[bucket] || {}
        for (const [k, item] of Object.entries(entries)) {
          if (assertRepoRelPath(item?.path, `${ctx} route.assets.${bucket}.${k}`)) {
            mediaChecked++
          }
        }
      }
      for (const bucket of ['videoSpine', 'videoSpineByNode', 'visualSpineByCostume']) {
        const entries = assets[bucket] || {}
        for (const [k, rig] of Object.entries(entries)) {
          if (assertRepoRelPath(rig?.skeleton, `${ctx} route.assets.${bucket}.${k}.skeleton`)) spineChecked++
          if (assertRepoRelPath(rig?.atlas, `${ctx} route.assets.${bucket}.${k}.atlas`)) spineChecked++
          for (const page of rig?.pages || []) {
            if (assertRepoRelPath(page, `${ctx} route.assets.${bucket}.${k}.page`)) spineChecked++
          }
        }
      }
    }

    if (catalog && catalog.profileId !== pid) {
      fail(`${ctx} catalog.json: profileId mismatch (${catalog.profileId} != ${pid})`)
    }
    if (timelineVisual && (!timelineVisual.nodes || Object.keys(timelineVisual.nodes).length === 0)) {
      fail(`${ctx} timeline-visual.json: missing or empty nodes`)
    }
    if (animCurves && (!animCurves.nodes || Object.keys(animCurves.nodes).length === 0)) {
      fail(`${ctx} animation-curves.json: missing or empty nodes`)
    }

    const clipSets = {}
    let oggChecked = 0
    if (audio) {
      if (audio.profileId !== pid) {
        fail(`${ctx} audio.json: profileId mismatch (${audio.profileId} != ${pid})`)
      }
      if (audio.r18Excluded !== true) {
        fail(`${ctx} audio.json: r18Excluded must be true`)
      }
      for (const lang of REQUIRED_VOICES) {
        const langObj = audio.languages?.[lang]
        if (!langObj) {
          fail(`${ctx} audio.json: missing language "${lang}"`)
          continue
        }
        if (typeof langObj.source === 'string' && langObj.source.toLowerCase().includes('_r18')) {
          fail(`${ctx} audio.json[${lang}]: R18 source is forbidden (${langObj.source})`)
        }
        const clips = langObj.clips || {}
        const keys = Object.keys(clips)
        clipSets[lang] = new Set(keys)
        if (langObj.clipCount !== keys.length) {
          fail(`${ctx} audio.json[${lang}]: clipCount=${langObj.clipCount} != actual ${keys.length}`)
        }
        for (const [k, clip] of Object.entries(clips)) {
          const rel = `${langObj.baseDir}/${clip.file}`
          if (assertRepoRelPath(rel, `${ctx} audio[${lang}].${k}`)) {
            if (!hasOggHeader(rel)) {
              fail(`${ctx} audio[${lang}].${k}: invalid OggS header in ${rel}`)
            }
            oggChecked++
          }
        }
        const idxLang = audioIndex?.profiles?.[String(pid)]?.languages?.[lang]
        if (!idxLang) {
          fail(`audio/glulink/index.json: missing profile ${pid} language ${lang}`)
        } else {
          if (idxLang.baseDir !== langObj.baseDir || idxLang.clipCount !== keys.length) {
            fail(`audio/glulink/index.json: mismatch for profile ${pid} ${lang}`)
          }
        }
      }
      if (clipSets['ja-JP'] && clipSets['ko-KR']) {
        const jaOnly = [...clipSets['ja-JP']].filter(k => !clipSets['ko-KR'].has(k))
        const krOnly = [...clipSets['ko-KR']].filter(k => !clipSets['ja-JP'].has(k))
        if (jaOnly.length || krOnly.length) {
          warn(`${ctx}: voice clip diff ja-only=${jaOnly.length}, ko-only=${krOnly.length}`)
        }
      }
    }

    summary.push({
      profileId: pid,
      costumeId: profile.costumeId,
      mediaChecked,
      spineChecked,
      oggChecked,
      jaClips: clipSets['ja-JP']?.size || 0,
      koClips: clipSets['ko-KR']?.size || 0,
    })
  }
}

console.log(`GluLink asset verification root: ${root}`)
console.log(JSON.stringify({ profiles: summary, warnings: warnings.length, errors: errors.length }, null, 2))
if (warnings.length) {
  console.warn('\nWarnings:')
  for (const w of warnings) console.warn(`  - ${w}`)
}
if (errors.length) {
  console.error('\nErrors:')
  for (const e of errors.slice(0, 50)) console.error(`  - ${e}`)
  if (errors.length > 50) console.error(`  ... and ${errors.length - 50} more`)
  process.exit(1)
}
console.log('\nOK: All GluLink assets, indexes, OGG headers, and manifest rules verified.')
