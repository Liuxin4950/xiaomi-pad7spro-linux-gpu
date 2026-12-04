# 已知界限与排查

> 当前发行版已于 2026-10-17 定为 [r3.5 最终版本](r3.5-efficiency.md)。本页方法继续供参考；早期版本、候选和测量按原日期保留，运行身份与边界以 [CURRENT-STATE](CURRENT-STATE.md) 为准。

更新：2026-10-17，当前 [r3.5 FPS 修复版](CURRENT-STATE.md)。

| 情况 | 已知事实 / 操作 |
|---|---|
| 开发/互联网/办公子菜单为空 | 曾因同步 gpu-run 时误复制 0664 权限而被 Garcon 自动隐藏，已恢复为 0755 并刷新面板；应用和分类未删除。后续同时检查入口可执行权限与内容哈希 |
| 入口已更新但旧应用未变 | 单实例仍复用旧主进程；保存工作后完整重开，查实际 renderer/Skia |
| 配置 120 Hz 不代表每秒 120 张新画面 | r3.5 定版的默认页面约 112–116 rAF/s，稳定真实 120 帧未证实；分别记录应用 rAF、WSI 提交、SF 呈现与显示来源关联 |
| 安装新 APK 后直接打开画面 | Activity renderer 与独立 X server 生命周期不同；分别核对映射哈希，不能据安装成功判断服务端已换版 |
| 单核满载或 idle 5 W | 独立测进程/线程；曾由搜狗 CursorAnchorInfo/Hook 忙循环造成，不把它直接归因于 Mali |
| daemon NullPointerException | 固件处理一条 NULL subclass 根事件不设防；已备份隔离，更新/新根事件可能复发 |
| 原生二维路径应用兼容问题 | `PAD_GPU_SKIA_BACKEND=angle` 是原来的 Mali 硬件路径；不自动切 CPU |
| WebKit | 有策略适配与 SHM 传输；不称端到端零拷贝，不向其注入 Electron 参数 |
| 显示颜色 / 菜单候选框遮挡 | 保持 BGRA 字节 Copy 与 X11 可见区域裁剪，不随意换 blit/剪裁 |
| 电流读数 / rAF / WSI 提交 | 不是长期续航或物理新画面 FPS，不能替代相同任务的完整对照 |
| 高版本 GL、sRGB、视频硬解 | 按真实能力检查；仍无全面支持承诺 |

## 2026-12-01 Chromium 页面崩溃

Chromium 152.0.7977.82 在访问腾讯云页面时曾因字体数据服务创建共享区失败而退出。崩溃前的系统调用中，`fallocate` 和 `pwrite64` 对共享文件返回 `ENOSPC`，随后 Chromium 在 `font_data_service_impl.cc` 触发 fatal。这个路径与页面 JavaScript 或 r3.7 透明窗口补丁无关。

当前 `/usr/local/bin/gpu-run` 对 Chromium/Electron 硬件入口加入 `--disable-dev-shm-usage`，让 Chromium 的共享文件使用 `TMPDIR=/tmp`，保留 ANGLE Vulkan、native Skia Vulkan 和 Mali 路径。隔离的腾讯云页面测试已经通过，页面 DOM 约 700 KiB，X11 测试窗口在 10 秒观察期内保持存活，GPU 进程实际映射 `/dev/mali0`。用户现有浏览器进程不会热加载这个启动器修改，需在保存工作后正常完全退出并重新打开 Chromium 才会使用新参数。

该修复已经验证共享区分配故障消失，仍需在平板日常浏览器会话中重新访问腾讯云并观察长时稳定性。长期稳定性、功耗和所有网页兼容性不由这次短时复现推导。

没有改系统分区、SELinux 策略或原厂 Mali 驱动。不要冻结/卸载/禁用系统服务来掩盖瓶颈，不要整库恢复 daemon 旧备份，也不要用全局 pkill 来“修复”图形问题。


## 2026-12-04 Termux:X11 Present-copy 候选

12 月 4 日构建了 present1 arm64 候选，修改延迟 GPU copy 目标判定及 Composite Damage 坐标。独立 Mali/X11 显示上的非合成窗口 popup 遮挡和窗口销毁后底图恢复检查通过。Composite 重定向回归夹具未完成有效呈现验证。用户反馈重启测试未见异常，但同日只读回读的已安装 APK 哈希仍是 argb1 的 b62b3ca2460370d6eda0fbb797d027d510bb008d96a674a6059298265ec71d66，未对应 present1 候选 1a4db21a565e093aa33a8a499d52f439f2736cba388aa1f594eee3f9813b6df3。该反馈与候选安装映射尚未关联，需核实候选进程身份后再记录为设备验收。候选与原 APK 回滚副本见 build/r3.7-present1-20261204/handoff/。
