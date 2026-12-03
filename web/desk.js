import {download, fileContent, request} from './api.js';
import {image, line, number, readings} from './readings.js';

const $ = id => document.getElementById(id);
const selection = id => $(id).value;
const int = id => $(id).value === '' ? null : Number($(id).value);
const windowFields = ['x', 'y', 'width', 'height'];
let catalog = {frames: [], profiles: [], results: []};
let shown = null;
let appliedWindow = null;
let busy = false;

function notice(message, error = false, target = $('notice')) {
  target.textContent = message;
  target.dataset.error = error;
}

async function perform(control, action, target) {
  if (busy) return;
  busy = true;
  const locked = [...document.querySelectorAll('button, select, input')].filter(field => !field.disabled);
  for (const field of locked) field.disabled = true;
  try { await action(); } catch (err) { notice(err.message, true, target); }
  finally {
    for (const field of locked) field.disabled = false;
    busy = false;
    if (control?.isConnected && control.closest('dialog')?.open) control.focus();
  }
}

function populate(id, rows, caption = record => record.name, desired = selection(id)) {
  $(id).replaceChildren(new Option('请选择', ''), ...rows.map(row => new Option(caption(row), row.id)));
  $(id).value = rows.some(row => row.id === desired) ? desired : rows[0]?.id || '';
}

function syncAlternate() {
  const result = current();
  populate('alternate', catalog.results.filter(row => row.scan === result?.scan && row.id !== result?.id), labelResult);
}

function labelResult(row) { return row.calibration.name + ' / ' + row.name; }
async function refresh(preferred) {
  catalog = await request('catalog');
  for (const role of ['scan', 'dark', 'flat']) populate(role, catalog.frames.filter(row => row.role === role));
  populate('profile', catalog.profiles.filter(row => row.status === 'active'));
  populate('result', catalog.results, labelResult, preferred);
  syncAlternate();
}

function current() { return catalog.results.find(result => result.id === selection('result')); }
function windowValues() { return windowFields.map(int); }
function selectedData() { return {result: shown, window: appliedWindow}; }
function referenceData() { return {dark: selection('dark'), flat: selection('flat'), floor: int('floor')}; }
function setFullWindow(result) {
  if (!result) return;
  for (const [i, value] of [0, 0, result.key.width, result.key.height].entries()) $(windowFields[i]).value = value;
}

function resetDifference() {
  image('difference-image', null);
  $('difference-stats').textContent = '选择同源校正记录进行对照';
}

async function loadResult() {
  const result = current();
  if (!result) return;
  if (shown !== result.id) {
    setFullWindow(result);
    $('black').value = 0;
    $('white').value = (2 ** result.key.depth) - 1;
    $('coordinate').value = 0;
  }
  const view = await request('view', {result: result.id, window: windowValues(), black: int('black'), white: int('white'), overlay: $('overlay').checked});
  shown = result.id;
  appliedWindow = view.window;
  $('subtitle').textContent = `${result.name} · ${result.key.device} · ${number(result.key.exposure)} μs · ${result.key.depth} 位`;
  $('geometry').textContent = `${result.key.width} × ${result.key.height} 像素`;
  $('window-text').textContent = `传感器 [${view.window.join(', ')}]`;
  image('original', view.original);
  image('corrected', view.corrected);
  readings(view.metrics);
  $('line-result').hidden = true;
  resetDifference();
}

function switchTab(difference) {
  $('pair').hidden = difference;
  $('difference').hidden = !difference;
  $('diff-controls').hidden = !difference;
  $('show-pair').setAttribute('aria-pressed', !difference);
  $('show-diff').setAttribute('aria-pressed', difference);
}

function click(id, action) { $(id).addEventListener('click', () => perform($(id), action)); }
function showDialog(id, form) { notice('', false, $(form).querySelector('.dialog-error')); $(id).showModal(); }
function onSubmit(id, action) {
  const form = $(id);
  form.addEventListener('submit', event => {
    event.preventDefault();
    const target = form.querySelector('.dialog-error');
    notice('', false, target);
    const fields = new FormData(form);
    perform(event.submitter, () => action(fields, form.closest('dialog')), target);
  });
}

document.querySelectorAll('[data-close]').forEach(button => button.addEventListener('click', () => button.closest('dialog').close()));
$('open-import').onclick = () => showDialog('import-dialog', 'frame-form');
$('publish').onclick = () => showDialog('publish-dialog', 'calibration-form');
$('open-verify').onclick = () => { $('verified').textContent = ''; showDialog('verify-dialog', 'verify-form'); };
$('show-pair').onclick = () => switchTab(false);
$('show-diff').onclick = () => switchTab(true);
$('result').onchange = () => perform(null, async () => { syncAlternate(); await loadResult(); });
$('alternate').onchange = resetDifference;
$('overlay').onchange = () => perform(null, loadResult);
click('demo', async () => { const demo = await request('demo', {}); await refresh(demo.result); await loadResult(); notice('已载入合成扫描与两套标定。'); });
click('assess', async () => {
  const evaluation = await request('assess', referenceData());
  const m = evaluation.response;
  $('reference').textContent = `有效 ${number(m.valid)} / ${number(m.pixels)} · 标尺 ${number(m.mean)} · 饱和 ${number(m.saturated)} · 弱跨度 ${number(m.weak)}`;
  notice('参考评价已更新。');
});
for (const id of ['dark','flat','floor']) $(id).addEventListener('input', () => { $('reference').textContent = ''; });
click('retire', async () => { await request('retire', {profile: selection('profile')}); await refresh(); notice('标定已停用。'); });
click('correct', async () => {
  const result = await request('correct', {scan: selection('scan'), profile: selection('profile')});
  await refresh(result.id); await loadResult(); notice('校正完成。');
});
click('apply-window', async () => { await loadResult(); if (current()) notice('已应用裁区和显示灰阶。'); });
click('reset-window', async () => { setFullWindow(current()); await loadResult(); });
click('line', async () => line(await request('line', {...selectedData(), axis: selection('axis'), coordinate: int('coordinate')})));
click('compare', async () => {
  const data = await request('compare', {left: shown, right: selection('alternate'), window: appliedWindow});
  const m = data.metrics;
  image('difference-image', data.difference);
  $('difference-stats').textContent = `共同有效 ${number(m.joint)} · 有差 ${number(m.changed)} · 平均有符号差 ${number(m.mean_delta)} · 仅当前 ${number(m.left_only)} · 仅另一侧 ${number(m.right_only)} · 均失效 ${number(m.neither)}`;
});
click('export', async () => { download(await request('export', selectedData(), true)); notice('已生成裁区包。'); });
onSubmit('frame-form', async (form, dialog) => {
  const result = await request('frames', {name: form.get('name'), role: form.get('role'), device: form.get('device'),
    exposure: Number(form.get('exposure')), content: await fileContent(form.get('file'), 4 * 1048576)});
  await refresh(); $(result.role).value = result.id; dialog.close(); notice(`已导入 ${result.name}。`);
});
onSubmit('calibration-form', async (form, dialog) => {
  const profile = await request('profiles', {...referenceData(), name: form.get('name')});
  await refresh(); if (profile.status === 'active') $('profile').value = profile.id;
  dialog.close(); notice(profile.status === 'active' ? '标定已发布。' : '同一标定记录已经停用。');
});
onSubmit('verify-form', async form => {
  $('verified').textContent = '';
  const result = await request('verify', {content: await fileContent(form.get('file'), 8 * 1048576)});
  $('verified').textContent = `核验通过 · [${result.window.join(', ')}] · 有效像素 ${number(result.metrics.valid)}`;
});
await perform(null, async () => { await refresh(); await loadResult(); });
