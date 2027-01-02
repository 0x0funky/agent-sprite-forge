/** @param {string} id @returns {HTMLElement} 按编号获取控件。 */
const el = id => document.getElementById(id)
const config = await (await fetch('/config')).json()
const { steps, defaults, limits } = config
const nav = document.querySelector('nav')
const tiles = ['before', 'now', 'ref', 'diff']
const controls = {}
let stage = 0, current, reference, selected, zoom, busy = false
el('engine').textContent = '● Forge · Python\n' + (config.kit ? '● Pixel Game Kit · Rust' : '○ 请运行 kit.py 启用 Rust')

/** @param {string} text @param {boolean} error @returns {void} 显示运行反馈。 */
function status(text, error = false) {
  el('status').textContent = text
  el('status').className = error ? 'error' : ''
}

/** @returns {object} 获取当前参数。 */
function settings() {
  return Object.fromEntries(Object.entries(controls).map(([key, field]) =>
    [key, field.type === 'number' ? field.valueAsNumber : field.value]))
}

/** @returns {void} 标出当前可调参数和跨引擎限制。 */
function options() {
  const cfg = settings()
  const forge = ['Forge','FFT','自相关'].includes(cfg.检测)
  controls.布网.parentNode.hidden = !forge
  controls.周期.parentNode.hidden = cfg.检测 !== '固定'
  controls.检测色数.parentNode.hidden = forge
  controls.容差.parentNode.hidden = cfg.背景 === '保留'
  controls.色数.parentNode.hidden = cfg.量化 === '跳过'
  el('hint').textContent = forge
    ? 'Forge 使用浮点边界。比较 Rust 采样时，请先选固定周期或 auto。'
    : '固定或英文小写检测器使用 Rust 切线。固定为 A 后只改采样，即可复用网格。'
}

/** @param {string} id @param {object|null} item @returns {void} 更新比较栏。 */
function tile(id, item) {
  const button = el(id)
  button.disabled = !item
  const img = button.querySelector('img')
  if (item) img.src = item.image.src
  else img.removeAttribute('src')
  button.title = item?.label || ''
  button.onclick = () => show(id, item)
}

/** @returns {void} 按最近邻缩放预览。 */
function resize() {
  if (!selected) return
  const box = el('viewport')
  const {naturalWidth:w, naturalHeight:h} = selected.image
  const scale = zoom || Math.min((box.clientWidth-6)/w, (box.clientHeight-6)/h)
  el('preview').width = Math.max(1, Math.round(w*scale))
  el('preview').height = Math.max(1, Math.round(h*scale))
  el('fit').textContent = Math.round(scale*100) + '% · 适应'
  el('size').textContent = selected.label + '  ·  ' + w + ' × ' + h
}

/** @param {string} id @param {object} item @returns {void} 切换查看的快照。 */
function show(id, item) {
  selected = item
  tiles.forEach(key => el(key).classList.toggle('active', id === key))
  el('preview').src = item.image.src
  zoom = 0
  resize()
}

/** @param {string} url @param {string} label @returns {Promise<object>} 解码无损快照。 */
async function snapshot(url, label) {
  const image = new Image()
  image.src = url
  await image.decode()
  return {image, label}
}

/** @returns {Promise<string>} 比较同尺寸图像，在透明背景上标出可见变化。 */
async function compare() {
  tile('diff', null)
  delete current.changes
  if (!reference) return '点击「固定为 A」保存当前结果，然后修改参数再次执行。'
  const a = reference.image, b = current.image
  if (a.width !== b.width || a.height !== b.height) return 'A、B 尺寸不同，未缩放或逐像素比较。'
  const canvas = document.createElement('canvas')
  canvas.width = a.width
  canvas.height = a.height
  const ctx = canvas.getContext('2d', {willReadFrequently:true})
  const [first, second] = [a,b].map(img => {
    ctx.clearRect(0,0,a.width,a.height)
    ctx.drawImage(img,0,0)
    return ctx.getImageData(0,0,a.width,a.height)
  })
  const x = first.data, y = second.data
  let changes = 0
  for (let i=0; i<x.length; i+=4) {
    if (x[i] !== y[i] || x[i+1] !== y[i+1] || x[i+2] !== y[i+2] || x[i+3] !== y[i+3]) {
      changes++
      x.set([255,112,86,255],i)
    } else x[i+3] = 0
  }
  ctx.putImageData(first,0,0)
  current.changes = changes
  tile('diff', await snapshot(canvas.toDataURL(), '差异'))
  return 'A · ' + reference.label + ' ｜ 变化 ' + changes + ' / ' + a.width*a.height + ' 像素（' +
    (100*changes/(a.width*a.height)).toFixed(2) + '%）'
}

/** @param {number} index @param {string} path @param {File|null} file @returns {Promise<void>} 执行并刷新结果。 */
async function execute(index, path='/run', file=null) {
  if (busy) return
  busy = true
  document.querySelector('main').inert = true
  document.querySelector('header').inert = true
  status('正在处理 · ' + steps[index][0])
  try {
    const cfg = settings()
    const response = await fetch(path, {method:'POST', headers:{'X-Pixel-Lab':'1'},
      body: path === '/run' ? JSON.stringify({end:index,cfg}) : file})
    const result = await response.json()
    if (!response.ok) throw new Error(result.error)
    if (path !== '/run') {
      reference = null
      tile('ref', null)
      el('filename').textContent = file?.name || 'ranger / source.png'
    }
    stage = index
    const name = steps[index][0]
    const label = index >= 4 ? name+' · '+cfg.检测+' / '+cfg.采样 : name
    current = {...await snapshot(result.image, label), cfg, stage, info:result.info, times:result.times}
    tile('before', result.before ? await snapshot(result.before, steps[index-1][0]) : null)
    tile('now', current)
    show('now', current)
    el('title').textContent = name
    el('run').textContent = index ? '执行到当前阶段' : '开始背景分离'
    document.querySelector('pre').textContent = JSON.stringify(result.info,null,2)
    Array.from(nav.children).forEach((button,i) => {
      button.classList.toggle('active', i === index)
      button.querySelector('span').textContent = i && i < result.times.length ? result.times[i]+' ms' : ''
    })
    const computed = result.done.map(i => steps[i][0]).join('、')
    status((computed ? '已计算 ' + computed : '已加载快照') + '\n' + await compare())
  } catch (err) { status(err.message,true) }
  finally {
    busy = false
    document.querySelector('main').inert = false
    document.querySelector('header').inert = false
  }
}

/** @param {string} url @param {string} filename @returns {void} 导出当前预览或记录。 */
function download(url, filename) {
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
}

for (const [index,[name,fields]] of steps.entries()) {
  const button = document.createElement('button')
  button.innerHTML = '<code>0'+index+'</code>'+name+'<span></span>'
  button.onclick = () => execute(index)
  nav.append(button)
  for (const [key,values] of Object.entries(fields)) {
    const label = document.createElement('label')
    label.textContent = key
    const field = document.createElement(Array.isArray(values) ? 'select' : 'input')
    if (Array.isArray(values)) {
      for (const value of values) field.add(new Option(value,value))
    } else {
      field.type = 'number'
      field.min = limits[key][0]
      field.max = limits[key][1]
      field.step = key === '周期' ? 'any' : '1'
      field.value = values
    }
    controls[key] = field
    field.name = key
    field.onchange = () => {
      options()
      status('参数已修改，点击左侧阶段或执行全部以更新快照。')
    }
    label.append(field)
    el('fields').append(label)
  }
}
el('run').onclick = () => execute(stage || 1)
el('all').onclick = () => execute(steps.length-1)
el('demo').onclick = () => execute(0,'/demo')
el('upload').onclick = () => el('file').click()
el('file').onchange = event => {
  const file = event.target.files[0]
  if (file) execute(0,'/upload',file)
  event.target.value = ''
}
el('reset').onclick = () => {
  for (const [key,value] of Object.entries(defaults)) controls[key].value = value
  options()
  execute(stage)
}
el('pin').onclick = async () => {
  reference = {...current}
  tile('ref', reference)
  status(await compare())
}
el('save').onclick = () => download(selected.image.src, selected.label+'.png')
el('report').onclick = () => {
  const report = JSON.stringify({file:el('filename').textContent,A:reference,B:current},
    (key,value) => key === 'image' ? undefined : value,2)
  download('data:application/json;charset=utf-8,'+encodeURIComponent(report),'像素实验.json')
}
el('fit').onclick = () => { zoom=0; resize() }
for (const [key,factor] of [['plus',1.5],['minus',1/1.5]]) {
  el(key).onclick = () => { zoom = el('preview').width/selected.image.width*factor; resize() }
}
window.onresize = resize
options()
await execute(0,'/demo')
