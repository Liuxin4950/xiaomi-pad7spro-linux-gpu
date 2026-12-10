# 当前状态（2026-12-10）

**平板的 Linux GPU 桥接已定版为 r3.7，用户确认 Codex 宠物黑底消失。** Linux 侧沿用已实测的 argb1 构建，Termux:X11 已更新至 present3 并通过用户复测。此前已核对 Linux 入口、Termux:X11 进程映射和 XFCE 合成器。IDEA 日常编辑器闪烁仍待用户实测。[r3.7 发布说明](r3.7-release.md)

**12 月 10 日，用户已安装并重启到 Termux:X11 present3，在平板日常使用中确认 Qoder 和 Chromium 纯色窗口问题修复。** 修复针对导入的 Mali Vulkan pixmap 行距为零：Qoder 的 1294×837 pixmap 曾将 837 行都显示成首行，Chromium 的 975 像素宽缓冲也报告零行距。补丁 0020 在首次 CPU 映射时读取并校验 Android 实际行距，再传给 X server 的复制操作。

同页 Qoder 在无合成器的首次显示中，X11 与应用内截图的 1,083,078 个可见像素全部一致。开启及关闭 XFCE 合成器分别验证了 Chromium 纵向四色、弹窗遮挡、移除弹窗及最小化恢复，并采样了 Android 输出。以上隔离验证与用户随后进行的日用平板重启和复测相互补充。用户确认重启后使用正常。当前 APK 的实时哈希和进程映射未在本次文档更新中重新读取。[实机记录](../evidence/x11-imported-row-stride-20261210.json) · [安装和回退](tablet-handoff.md)

2026-12-01 追加 Chromium 共享区稳定性修复。系统 `/usr/local/bin/gpu-run` 已更新，对 Chromium/Electron 硬件启动增加 `--disable-dev-shm-usage`，使用现有 `/tmp` 作为 Chromium 临时共享文件路径，GPU 后端保持原样。隔离腾讯云页面复现和修复后短时 X11 Mali 验证见[证据](../evidence/chromium-shm-stability-20261201.json)。当前 Chromium 进程不会热加载新参数，需在保存工作后正常重开浏览器。原 launcher 备份和哈希见证据文件。

## 安装 present3 前的运行身份回读

| 对象 | 实机回读 |
|---|---|
| 设备和系统 | Xiaomi Pad 7S Pro，Android 17 / API 37 / OS4.0.6.0.XOTCNXM |
| 全局 Linux GPU 入口 | `/usr/local/bin/gpu-run` 指向 `/opt/pad7spro-gpu-r36-argb1/bin/gpu-run` |
| WSI SHA-256 | `3cae05f074c9615e59fb2a8e601997c772383df3c9ae79d13a4369038675fe16` |
| X11 前端与 server | 同一 `1.03.01-d55f1b7-gpu-r3.6-argb1` APK，SHA-256 为 `b62b3ca2460370d6eda0fbb797d027d510bb008d96a674a6059298265ec71d66` |
| XFCE | `use_compositing=true`，`vblank_mode=xpresent`。启动后 `_NET_WM_CM_S0` 有实际所有者 |

## 透明窗口实机记录

WSI 0013 按窗口深度导入 pixmap，并按实际 visual 报告透明模式。X11 0018 在创建和转换 32 位窗口缓冲时保留 alpha。补丁前，半透明红从源图像的 `0x80800000` 变为窗口缓冲的 `0xFF800000`。候选经 Mali 提交后，全透明、半透明红和不透明红三个样例的窗口读回分别为 `0x00000000`、`0x80800000`、`0xFFFF0000`。

日用桌面在北京时间 00:02 完成启动核对。宠物窗口为 32 位，3,782 个采样点中有 3,740 个完全透明。另在独立显示上用 IDEA 自带的 JBR 和两种底色完成 8 轮图标、浮窗移动与底图恢复的 Android 画面检查。首次因安装脚本读取文件大小出错而重开旧桌面，修正后已核对安装回执和前后端映射。见[部署证据](../evidence/r3.6-argb1-20261201.json)和[回退步骤](tablet-handoff.md)。

## 2026-11-25 Linux r3.6 候选已激活

- 新候选前缀：`/opt/pad7spro-gpu-r36-20261125`；构建目录：`build/r3.6-linux-20261125/`。由锁定源码在 aarch64 fresh build，使用 `scripts/install.sh` 以独立前缀安装。
- `gpu-run doctor`、`run-gpu --headless probe` 和 `gpu-run ahb` 报告 `AHB_ALLOCATE_SEND_RECEIVE_READBACK_RELEASE_OK`，`probe-present --motion` 已通过；探针识别 `Mali-G925-Immortalis` 并报告 `VULKAN_DEVICE_SUBMIT_READBACK_OK`、`VULKAN_SWAPCHAIN_RECREATE_PRESENT_OK`。
- 已通过 `scripts/activate-release.py` 原子切换 `/usr/local/bin/{gpu-run,gpu-launcher,run-gpu,gpu-env}`，同步 Termux 启动脚本，备份在 `/opt/cc-switch-update-helper/backups/r3.6-activation-20261125/`。X11 重启后 XFCE 已恢复。CC Switch PID 28773 已经通过统一入口重新启动，maps 中可见 r3.6 sysvk/libhybris/WSI、Mali 与 Mesa EGL；短时启动日志报告主窗口已显示。Zink 对缺少两个基础 feature 有警告，尚未完成长时闪烁/透明度验收。
- Termux:X11 最新锁定 0015–0017 的 rc1 APK 已安装，前端/server PID 21872/21829 均映射 APK `b5f92532…`（inode 2803251）。安装前旧 APK `5aed7953…` 已备份至 `/opt/cc-switch-update-helper/backups/r3.6-x11-apk-20261125/installed-before.apk`。
- 详细实现路线、透明度处理边界和新 chroot 复现步骤见 [r3.6 实现路线](r3.6-implementation-plan.md)；构建证据见 `evidence/r3.6-linux-candidate-20261125.json`；激活、安装、当前映射证据见 `evidence/r3.6-deployment-20261125.json`。

## 2026-11-25 通用入口补充

- 新增 `bin/run-gpu` 与 `bin/gpu-env`，并建立对应系统链接；初始安装在 r3.5，随后已由 r3.6 激活事务切换到新前缀。原始备份在 `/opt/cc-switch-update-helper/backups/gpu-common-env-20261125/`，r3.6 激活备份见上文。`run-gpu 应用 参数` 默认使用 auto 硬件路由；`source /usr/local/bin/gpu-env` 导出共用 Vulkan/Zink/Mali 环境。
- 新 chroot 可使用 `scripts/install-global-env.sh` 安装 Bash 登录 profile hook；默认仅预览，写入时必须指定新备份目录。
- 当前 XFCE 会话早已从 `gpu-run gl ... startxfce4` 继承 r3.5 Vulkan/Zink/Mali 环境，本次没有重启会话。`gpu-env` 把同一套公共变量显式化，供新 chroot 的桌面会话和登录 shell 复用；WebKit preload 与 Electron 参数仍按应用单独处理。
- 入口可让后续启动的普通 Vulkan/Zink 客户端继承 Mali 环境；需专用启动参数或本身使用 CPU 绘制的应用仍需适配与实测。现存 XFCE/应用进程不会热加载新前缀；需在安全时段正常重启相应会话/应用。

## 本轮收敛

- X11 固定基线加 0015 独立 SurfaceControl 光标及空 state 防护、0016 光标独立唤醒、0017 Android 鼠标源无缓冲分发，全部进入 `sources.lock.json`，不再依赖手工拼装候选源码。
- Linux WSI 保持 0012，不纳入 Writer 退出崩溃实验。保留真实 Mali、Skia Vulkan / ANGLE Vulkan / Zink 路径和统一 gpu-run，没有自动 CPU 回退。
- Fcitx5 已运行时跳过；Clipman 禁用重复 XDG 项并检查已有 D-Bus 实例。本轮纠正 `TryExec` 格式，保留剪贴板内容。
- Termux 启动器支持 HOME/PREFIX/rootfs 配置；工具可创建缺失入口、保存原件、检查冲突并回退。取消启动期间重复重启 adbd；ADB 观察失败仍不能触发桌面清理。

## 验收边界

- 历史 r3.5：native 提交约 117/s，默认 Chromium 约 112–116 rAF/s；712704 个物理像素零差异。这不是当前鼠标物理 FPS。
- 独立光标已有实机样本证明移动、换形、隐藏可不增加主 Surface 整帧绘制；主帧门控、拷贝顺序、空 state、光标唤醒回归通过。不能由此宣称降低整机功耗或达到物理 120 FPS。
- 鼠标第一包用户反馈部分改善，第二包反馈与第一包无区别；实际输入曾有约 91 ms 坐标停顿，期间内核仍收到移动。相对捕获后样本不是受控 A/B，仍未验收。
- Greezer 曾冻结 Termux/Widget 共享 UID；Widget 的 PowerKeeper `noRestrict` 曾重置，长期防冻结、锁屏恢复和续航未验收。
- 隔离 HOME 迁移测试通过；没有卸载当前 Termux或完成干净设备端到端验收。保留 rootfs 的快捷接入与恢复出厂后的从零安装必须区分。

## 文档入口

- [安装与更换 Termux](setup.md)：快捷入口 `scripts/bootstrap-termux.sh`。
- [r3.6 发布说明与架构审查](r3.6-release.md)、[机器证据](../evidence/r3.6-release-preparation-2026-11-11.json)。
- [维护与回退](tablet-handoff.md)。
- 历史事实：[研发记录](r3.6-development.md)、[鼠标证据](../evidence/r3.6-cursor-independent-wake-2026-11-11.json)、[OS4 稳定性](os4-stability-2026-11-10.md)、[r3.5 定版](r3.5-efficiency.md)。
- [整理前全文](history/2026-11-11-CURRENT-STATE-before-release-consolidation.md)。历史 APK、CSV、trace 不改值。

APK 切换先准备、校验、备份并由用户安排安全会话切换；不得全局 pkill 或自动重启 Termux。正式状态以证据为准，不能根据文件名推断。

## 2026-12-04 Termux:X11 Present-copy 候选

已基于锁定的 d55f1b7 + 0018 源码完成新鲜 arm64 native 构建与 APK 签名，候选版名为 1.03.01-d55f1b7-gpu-r3.7-present1，SHA-256 为 1a4db21a565e093aa33a8a499d52f439f2736cba388aa1f594eee3f9813b6df3。修复把共享屏幕/继承 pixmap 的 Present copy 留给带 GC clip 的 X server 复制路径，并修正重定向窗口 GPU copy 的 Damage 屏幕坐标。候选包及安装前 APK、补丁、回归摘要和校验表位于 build/r3.7-present1-20261204/handoff/。

用户于 12 月 4 日反馈已重启并测试，未复现问题。随后只读核对却发现当前安装包和两个运行进程仍对应旧 argb1 APK，SHA-256 为 b62b3ca2460370d6eda0fbb797d027d510bb008d96a674a6059298265ec71d66，versionName 为 1.03.01-d55f1b7-gpu-r3.6-argb1。present1 候选 SHA-256 为 1a4db21a565e093aa33a8a499d52f439f2736cba388aa1f594eee3f9813b6df3，尚未映射到当前进程。独立 :198 Mali 测试显示验证了非合成 Present 窗口的弹窗遮挡与 unmap 暴露恢复，renderer 为 Mali-G925-Immortalis。Composite 重定向自动夹具没有形成有效 damage 序列。现有实机的通过反馈尚不能对应到候选包，该候选的平板验证状态待核实。
