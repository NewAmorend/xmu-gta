import './launcher.css'
import type { GameSession } from './scene/multiplayer'

const RANDOM_NAMES = [
  '嘉庚晚风', '敬贤车神', '芙蓉黑天鹅', '南强冲浪手', '东门等车人',
  '翔安夜跑人', '一期干饭王', '白城听海', '群贤漫步者', '鹭岛骑行侠',
  '建南星光', '演武场风声', '思源湖影', '凌云路早八', '笃行不倦',
]

const COVER_SLIDES = [
  { url: '/ui/cover/east-gate.webp', label: '翔安 · 东门（廈門大學）', tip: '踏出东门大道便是敬贤路，红棚报到点就在前方，可免费借用凤凰自行车。' },
  { url: '/ui/cover/dewang.jpg', label: '翔安 · 德旺图书馆', tip: '南强 1 线厦门金龙纯电公交招手即停，按 E / F 上下车，按 V 切换 360° 自由视角。' },
  { url: '/ui/cover/swan-pond.webp', label: '八闽园 · 黑天鹅湖', tip: '校园水系与亭台沿路相连，湖畔黑天鹅会悠闲游弋，按 K 随时存档、按 L 读档。' },
  { url: '/ui/cover/bridge-night.jpg', label: '德旺图书馆 · 跨湖石桥夜景', tip: '夜色下可切换天气/昼夜查看嘉庚楼群灯火与石桥倒影，联机模式下还能看见在线同学。' },
  { url: '/ui/cover/furong-lake.webp', label: '思明 · 芙蓉湖与拱桥', tip: '点击右下角或按 M 键可随时跨校区前往思明山海校区与马来西亚分校。' },
]

// Slides change only on request for users who ask the system for less motion.
const stillMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

function randomNick() {
  const base = RANDOM_NAMES[Math.floor(Math.random() * RANDOM_NAMES.length)]
  const num = Math.floor(10 + Math.random() * 89)
  return `${base}${num}`
}

async function fetchOnlineCount(): Promise<{ ok: boolean; online: number }> {
  try {
    const r = await fetch('/api/health', { cache: 'no-store' })
    if (!r.ok) return { ok: false, online: 0 }
    const d = await r.json()
    return { ok: !!d.ok, online: Number(d.online) || 0 }
  } catch {
    return { ok: false, online: 0 }
  }
}

async function checkNickname(name: string): Promise<{ available: boolean; message: string; normalized?: string }> {
  const trimmed = name.trim().replace(/\s+/g, ' ')
  if ([...trimmed].length < 2) return { available: false, message: '昵称至少需要 2 个字符' }
  if ([...trimmed].length > 16) return { available: false, message: '昵称最多 16 个字符' }
  if (/[\u0000-\u001f\u007f<>]/.test(trimmed)) return { available: false, message: '不能包含控制字符或 < >' }
  try {
    const r = await fetch(`/api/check-name?name=${encodeURIComponent(trimmed)}`, { cache: 'no-store' })
    if (!r.ok) return { available: false, message: '联机服务暂不可用，可先体验单人模式' }
    const d = await r.json()
    return {
      available: !!d.available,
      message: d.available ? `✓ 「${trimmed}」可以使用` : (d.message || '该昵称已被占用'),
      normalized: d.normalized,
    }
  } catch {
    return { available: false, message: '联机服务暂不可用，可先体验单人模式' }
  }
}

/** Shows the GTA VI-inspired landing screen and returns the chosen solo/online session. */
export function showLauncher(): Promise<GameSession> {
  return new Promise((resolve) => {
    const root = document.createElement('div')
    root.id = 'xmu-launcher'
    const slidesHtml = COVER_SLIDES.map(
      (s, i) => `<div class="xl-slide${i === 0 ? ' is-active' : ''}" style="background-image:url('${s.url}')"></div>`,
    ).join('')
    const dotsHtml = COVER_SLIDES.map(
      (s, i) => `<button type="button" class="xl-dot-btn${i === 0 ? ' is-active' : ''}" data-idx="${i}" aria-label="${s.label}"></button>`,
    ).join('')
    root.innerHTML = `
      <div class="xl-slides">${slidesHtml}</div>
      <div class="xl-grade"></div>
      <div class="xl-vignette"></div>
      <div class="xl-shell">
        <div class="xl-topbar">
          <div class="xl-chip">翔安校区 · 东门</div>
          <div class="xl-chip" id="xl-online-badge"><span class="xl-dot offline" id="xl-online-dot"></span><span id="xl-online-text">正在检测联机人数…</span></div>
        </div>
        <div class="xl-hero">
          <div class="xl-kicker">Xiamen University · Lu Island</div>
          <h1 class="xl-logo">
            <span class="xl-logo-main">XMU</span>
            <span class="xl-logo-accent">GTA</span>
          </h1>
          <div class="xl-subtitle">鹭岛新生　·　九月报到日</div>
          <div class="xl-actions">
            <button type="button" class="xl-btn xl-btn-primary" id="xl-solo">
              <span class="xl-btn-title">单人模式</span>
              <span class="xl-btn-sub">SOLO · 立即出发</span>
            </button>
            <button type="button" class="xl-btn" id="xl-online">
              <span class="xl-btn-title">多人联机</span>
              <span class="xl-btn-sub">ONLINE · 同校实时漫游</span>
            </button>
          </div>
          <div class="xl-join-panel" id="xl-join-panel">
            <div class="xl-join-label">
              <span>填写你的联机昵称（每人唯一）</span>
              <button type="button" class="xl-random-btn" id="xl-random">随机一个</button>
            </div>
            <div class="xl-input-row">
              <input class="xl-input" id="xl-nick" type="text" maxlength="16" placeholder="例如：嘉庚晚风" autocomplete="off" />
              <button type="button" class="xl-go-btn" id="xl-go">进入校园</button>
            </div>
            <div class="xl-hint" id="xl-hint">支持 2–16 个中文、字母或数字，进入后会在角色头顶显示</div>
          </div>
        </div>
        <div class="xl-bottom">
          <div class="xl-slide-meta">
            <span class="xl-dots">${dotsHtml}</span>
            <span id="xl-scene-label">${COVER_SLIDES[0].label}</span>
          </div>
          <div class="xl-campuses">
            <a href="?campus=siming">思明校区</a>
            <a href="?campus=malaysia">马来西亚分校</a>
          </div>
        </div>
      </div>
    `
    document.body.append(root)

    const dot = root.querySelector('#xl-online-dot') as HTMLSpanElement
    const onlineText = root.querySelector('#xl-online-text') as HTMLSpanElement
    const panel = root.querySelector('#xl-join-panel') as HTMLDivElement
    const input = root.querySelector('#xl-nick') as HTMLInputElement
    const hint = root.querySelector('#xl-hint') as HTMLDivElement
    const goBtn = root.querySelector('#xl-go') as HTMLButtonElement

    let onlineAlive = false
    const saved = (() => { try { return localStorage.getItem('xmu-gta-nick') || '' } catch { return '' } })()
    if (saved) input.value = saved

    const refreshOnline = async () => {
      const status = await fetchOnlineCount()
      onlineAlive = status.ok
      dot.classList.toggle('offline', !status.ok)
      onlineText.textContent = status.ok ? `联机大厅 · ${status.online} 人在线` : '联机大厅暂离线（可单人游玩）'
    }
    refreshOnline()
    const poll = window.setInterval(refreshOnline, 8000)

    let checkSeq = 0
    const liveCheck = async () => {
      const v = input.value
      if (!v.trim()) {
        hint.className = 'xl-hint'
        hint.textContent = '支持 2–16 个中文、字母或数字，进入后会在角色头顶显示'
        return
      }
      const seq = ++checkSeq
      const res = await checkNickname(v)
      if (seq !== checkSeq) return
      hint.className = `xl-hint ${res.available ? 'ok' : 'err'}`
      hint.textContent = res.message
    }
    let debounce = 0
    input.addEventListener('input', () => {
      clearTimeout(debounce)
      debounce = window.setTimeout(liveCheck, 220)
    })

    const slideEls = [...root.querySelectorAll('.xl-slide')] as HTMLDivElement[]
    const dotBtns = [...root.querySelectorAll('.xl-dot-btn')] as HTMLButtonElement[]
    const sceneLabel = root.querySelector('#xl-scene-label') as HTMLSpanElement
    let coverIdx = 0
    const showSlide = (idx: number) => {
      coverIdx = ((idx % COVER_SLIDES.length) + COVER_SLIDES.length) % COVER_SLIDES.length
      slideEls.forEach((s, i) => s.classList.toggle('is-active', i === coverIdx))
      dotBtns.forEach((d, i) => d.classList.toggle('is-active', i === coverIdx))
      sceneLabel.textContent = COVER_SLIDES[coverIdx].label
    }
    dotBtns.forEach((btn) => {
      btn.onclick = () => showSlide(Number(btn.dataset.idx) || 0)
    })
    const slidePoll = stillMotion() ? 0 : window.setInterval(() => showSlide(coverIdx + 1), 5600)

    const finish = (session: GameSession) => {
      clearInterval(poll)
      clearInterval(slidePoll)
      root.classList.add('is-hidden')
      window.setTimeout(() => root.remove(), 580)
      resolve(session)
    }

    ;(root.querySelector('#xl-solo') as HTMLButtonElement).onclick = () => {
      finish({ mode: 'solo', nickname: '' })
    }

    ;(root.querySelector('#xl-online') as HTMLButtonElement).onclick = () => {
      panel.classList.add('is-open')
      input.focus()
      if (input.value.trim()) liveCheck()
    }

    ;(root.querySelector('#xl-random') as HTMLButtonElement).onclick = () => {
      input.value = randomNick()
      liveCheck()
    }

    const submitOnline = async () => {
      goBtn.disabled = true
      hint.className = 'xl-hint'
      hint.textContent = '正在校验昵称是否可用…'
      const res = await checkNickname(input.value)
      goBtn.disabled = false
      if (!res.available) {
        hint.className = 'xl-hint err'
        hint.textContent = res.message
        if (!onlineAlive) {
          hint.textContent = '联机服务暂未连接，请稍后重试或选择单人模式'
        }
        return
      }
      const nick = input.value.trim().replace(/\s+/g, ' ')
      try { localStorage.setItem('xmu-gta-nick', nick) } catch {}
      finish({ mode: 'online', nickname: nick })
    }

    goBtn.onclick = submitOnline
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') submitOnline()
    })
  })
}

/** Shows the GTA-style map loading screen driven by real milestone progress callbacks. */
export function showLoadingScreen(mode: 'solo' | 'online', nickname: string) {
  const el = document.createElement('div')
  el.id = 'xmu-loading'
  const slidesHtml = COVER_SLIDES.map(
    (s, i) => `<div class="xload-slide${i === 0 ? ' is-active' : ''}" style="background-image:url('${s.url}')"></div>`,
  ).join('')
  el.innerHTML = `
    <div class="xload-slides">${slidesHtml}</div>
    <div class="xl-grade"></div>
    <div class="xl-vignette"></div>
    <div class="xload-badge"></div>
    <div class="xload-row">
      <div class="xload-tip-box">
        <div class="xload-place" id="xload-place">${COVER_SLIDES[0].label}</div>
        <div class="xload-tip" id="xload-tip">${COVER_SLIDES[0].tip}</div>
      </div>
      <div class="xload-status-box">
        <div class="xload-ring"></div>
        <div class="xload-meta">
          <div class="xload-label"><span id="xload-label">正在准备地图资源…</span><span id="xload-pct">8%</span></div>
          <div class="xload-bar"><div class="xload-fill" id="xload-fill"></div></div>
        </div>
      </div>
    </div>
  `
  // Nicknames are validated, but textContent keeps the badge plain text regardless.
  ;(el.querySelector('.xload-badge') as HTMLDivElement).textContent =
    mode === 'online' ? `多人联机 · ${nickname}` : '单人模式 · 鹭岛新生'
  document.body.append(el)

  const slideEls = [...el.querySelectorAll('.xload-slide')] as HTMLDivElement[]
  const placeEl = el.querySelector('#xload-place') as HTMLDivElement
  const tipEl = el.querySelector('#xload-tip') as HTMLDivElement
  const labelEl = el.querySelector('#xload-label') as HTMLSpanElement
  const pctEl = el.querySelector('#xload-pct') as HTMLSpanElement
  const fillEl = el.querySelector('#xload-fill') as HTMLDivElement

  let slideIdx = 0
  const slideTimer = stillMotion() ? 0 : window.setInterval(() => {
    slideIdx = (slideIdx + 1) % COVER_SLIDES.length
    slideEls.forEach((s, i) => s.classList.toggle('is-active', i === slideIdx))
    placeEl.textContent = COVER_SLIDES[slideIdx].label
    tipEl.textContent = COVER_SLIDES[slideIdx].tip
  }, 3600)

  let bestPct = 8
  return {
    progress(pct: number, label: string) {
      bestPct = Math.max(bestPct, Math.min(100, Math.round(pct)))
      labelEl.textContent = label
      pctEl.textContent = `${bestPct}%`
      fillEl.style.width = `${bestPct}%`
    },
    done() {
      clearInterval(slideTimer)
      labelEl.textContent = '欢迎来到厦门大学！'
      pctEl.textContent = '100%'
      fillEl.style.width = '100%'
      window.setTimeout(() => {
        el.classList.add('is-hidden')
        window.setTimeout(() => el.remove(), 600)
      }, 280)
    },
  }
}
