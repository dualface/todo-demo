# 待办主题

默认使用亮色。系统偏好暗色时，`prefers-color-scheme: dark` 自动应用暗色配色。主题只使用系统字体，不请求外部资源。开启“减少动画”时，按钮和复选框不播放过渡或动画。

## 设计变量

| 变量 | 用途 | 亮色 | 暗色 |
| --- | --- | --- | --- |
| `--color-bg` | 页面背景、普通控件悬停背景 | `#eef2ff` | `#101427` |
| `--color-surface` | 卡片和控件背景 | `#fff` | `#1b2239` |
| `--color-text` | 正文与普通控件文字 | `#192340` | `#eef2ff` |
| `--color-text-muted` | 空状态和剩余数量等辅助文字 | `#505e77` | `#b3bfd7` |
| `--color-border` | 控件边框 | `#7786a1` | `#6a7a95` |
| `--color-primary` | 添加按钮、当前筛选、已选复选框的背景 | `#4338ca` | `#b9b5ff` |
| `--color-primary-hover` | 主色控件的悬停背景 | `#3730a3` | `#d1ceff` |
| `--color-on-primary` | 主色背景上的文字和勾选标记 | `#fff` | `#211951` |
| `--color-danger` | 删除按钮文字和错误提示 | `#a42042` | `#ff9bad` |
| `--color-done` | 已完成待办的标题 | `#376257` | `#9acbba` |
| `--color-focus` | 键盘焦点环 | `#6240c3` | `#c3a8ff` |
| `--color-divider` | 卡片边框、待办行分隔线 | `#e0e6f2` | `#323c56` |
| `--radius` | 控件圆角基准 | `0.75rem` | 同亮色 |
| `--shadow` | 卡片阴影 | `0 1rem 3rem #283b6724` | `0 1rem 3rem #0006` |
| `--font-family` | 系统字体栈 | `system-ui, -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif` | 同亮色 |
| `--font-size` | 基础字号 | `1rem` | 同亮色 |
| `--space` | 间距单位 | `0.5rem` | 同亮色 |
| `--transition` | 控件过渡时长和缓动 | `150ms ease` | 同亮色 |

## 对比度

按 [WCAG 2.2 相对亮度与对比度定义](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance) 计算。每个 sRGB 通道先用 8 位数值除以 255，得归一化值 `c`。当 `c ≤ 0.04045` 时，线性值为 `c / 12.92`，否则为 `((c + 0.055) / 1.055)^2.4`。用线性通道计算 `L = 0.2126R + 0.7152G + 0.0722B`，对比度为 `(较亮的 L + 0.05) / (较暗的 L + 0.05)`。表中显示到小数点后两位，先用未舍入值判断是否达标。

| 前景 | 背景 | 亮色 | 暗色 | 门槛 | 两套均达标 |
| --- | --- | ---: | ---: | ---: | --- |
| `--color-text` | `--color-bg` | 13.85:1 | 16.31:1 | 4.5:1 | 是 |
| `--color-text` | `--color-surface` | 15.49:1 | 14.07:1 | 4.5:1 | 是 |
| `--color-on-primary` | `--color-primary` | 7.90:1 | 8.41:1 | 4.5:1 | 是 |
| `--color-on-primary` | `--color-primary-hover` | 9.93:1 | 10.57:1 | 4.5:1 | 是 |
| `--color-text-muted` | `--color-surface` | 6.54:1 | 8.51:1 | 4.5:1 | 是 |
| `--color-text-muted` | `--color-bg` | 5.85:1 | 9.86:1 | 4.5:1 | 是 |
| `--color-focus` | `--color-bg` | 6.18:1 | 9.00:1 | 3:1 | 是 |
| `--color-focus` | `--color-surface` | 6.91:1 | 7.77:1 | 3:1 | 是 |
| `--color-danger` | `--color-surface` | 7.33:1 | 7.90:1 | 4.5:1 | 是 |
| `--color-danger` | `--color-bg` | 6.56:1 | 9.16:1 | 4.5:1 | 是 |
| `--color-done` | `--color-surface` | 6.89:1 | 8.71:1 | 4.5:1（卡片要求 3:1） | 是 |
| `--color-border` | `--color-surface` | 3.68:1 | 3.62:1 | 3:1 | 是 |
| `--color-border` | `--color-bg` | 3.29:1 | 4.20:1 | 3:1 | 是 |
