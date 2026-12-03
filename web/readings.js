const $ = id => document.getElementById(id);
const format = new Intl.NumberFormat('zh-CN', {maximumFractionDigits: 2});
export const number = value => value === null ? '—' : format.format(value);
const labels = ['有效', '跨度不足', '空窗饱和', '扫描饱和', '低于遮光', '输出截顶'];
const colors = ['#278c74', '#e79935', '#f56c93', '#a57cf9', '#33b9d1', '#f85f42'];

export function image(id, src) {
  const target = $(id);
  if (src) target.src = src;
  else target.removeAttribute('src');
  target.hidden = !src;
}

export function readings(metrics) {
  const {histogram, status_counts, valid, pixels, mean} = metrics;
  const max = Math.max(1, ...histogram.bins);
  $('histogram').replaceChildren(...histogram.bins.map((count, index) => {
    const bar = document.createElement('i');
    bar.style.height = `${count * 100 / max}%`;
    bar.title = `区间 ${index + 1} · ${number(count)} 像素`;
    return bar;
  }));
  $('hist-low').textContent = number(histogram.black);
  $('hist-high').textContent = number(histogram.white);
  $('outside').textContent = `低于显示窗 ${number(histogram.below)} · 高于显示窗 ${number(histogram.above)}`;
  $('metrics').replaceChildren(...[['总像素', number(pixels)], ['有效像素', number(valid)], ['有效均值', number(mean)]].map(([label, value]) => {
    const wrap = document.createElement('div');
    const caption = document.createElement('span');
    const reading = document.createElement('b');
    caption.textContent = label;
    reading.textContent = value;
    wrap.append(caption, reading);
    return wrap;
  }));
  $('status-legend').replaceChildren(...labels.map((label, index) => {
    const row = document.createElement('li');
    const swatch = document.createElement('i');
    swatch.style.background = colors[index];
    row.append(swatch, `${label} ${number(status_counts[index])}`);
    return row;
  }));
}

export function line(data) {
  const table = document.createElement('table');
  const head = table.createTHead().insertRow();
  for (const label of [data.axis === 'row' ? '传感器 X' : '传感器 Y', '原始', '校正', '状态']) {
    const cell = document.createElement('th');
    cell.textContent = label;
    head.append(cell);
  }
  const body = table.createTBody();
  data.original.forEach((value, index) => {
    const row = body.insertRow();
    for (const sample of [data.start + index, value, data.corrected[index], labels[data.status[index]]]) row.insertCell().textContent = sample;
  });
  $('line-result').replaceChildren(table);
  $('line-result').hidden = false;
}
