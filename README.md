# 银窗 · 胶片扫描校正台

银窗是一套在浏览器里操作的扫描校正工作台。导入灰度扫描、遮光参考和空窗参考后，可评估灯场响应、读出原始与校正灰阶、检查异常点，并交付保留原传感器坐标的裁区图。

## 启动

需要 Python 3.12 或更高版本和带原生 JavaScript 模块支持的现代浏览器。依赖安装后可离线运行。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m aperture
```

在浏览器打开 `http://127.0.0.1:8036`，点击「载入演示」。页面展示一张合成灰度胶片和两套标定。切到「标定差异」可以核对两版结果的共同有效域与独有有效域。裁区填写的是原图坐标，点击「应用」后更新前后对照与直方图。扫描线剖面可按原图行或列读取。「下载裁区包」导出选定裁区；可在「核验交付包」重新打开它。

默认数据文件为 `.silver-aperture/aperture.sqlite3`。用 `python -m aperture --port 8046 --data /path/to/aperture.sqlite3` 可以切换端口或数据文件。一个 SQLite 文件由一个本地银窗服务使用。每张 PNG 上限 4 MiB、边长上限 4096、像素数上限 1,048,576。裁区交付包核验支持最多 8 MiB。[项目规格](PROJECT_SPEC.md)说明准确的标定、状态和坐标口径。

## HTTP 接口

接口均位于 `/api/aperture/`。`catalog` 使用 GET，其余使用 JSON POST。表中的 `result`、`profile` 和帧引用使用目录返回的 `id`。上传的 `content` 是无前缀 Base64。`window` 省略时表示全幅。

| 路径 | 输入及结果 |
|---|---|
| `catalog` | 列出帧、标定和校正记录 |
| `frames` | `name, role: scan/dark/flat, device, exposure, content` → 帧 |
| `assess` | `dark, flat, floor` → 有效参考响应 |
| `profiles` | `dark, flat, floor, name` → 标定 |
| `retire` | `profile` → 停用的标定，相同请求可重复 |
| `correct` | `scan, profile` → 校正记录，同一活动标定下的请求可重复 |
| `view` | `result, window, black, white, overlay` → 两次预览及统计；`black`、`white` 默认为采集位深的范围，`overlay` 默认开启 |
| `line` | `result, window, axis: row/column, coordinate` → 一条原图坐标上的采样 |
| `compare` | `left, right, window` → 同源对照和 B−A 差异图 |
| `export` | `result, window` → ZIP，含 `corrected.png`、`status.png`、`aperture.json` |
| `verify` | `content` → 独立核验 ZIP 的通道、坐标、摘要和重算结果 |
| `demo` | `{}` → 合成扫描的两次校正标识 |

## 构建与走查

完整审计还用 Node.js 检查浏览器模块的语法。

```sh
python -m compileall -q aperture scripts
python scripts/walkthrough.py all
```

走查在临时 SQLite 库启动真实 HTTP 服务，提供可复算的微型采集，覆盖成功路径和有意义的拒绝路径。可按 `python scripts/walkthrough.py --help` 列出的工作流运行。自动化测试套件延后。
