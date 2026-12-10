# 从固定源码构建

> 当前为 [r4.0](r4.0-release.md)。Linux WSI 构建需要 XCB Render 开发文件（Debian 包 `libxcb-render0-dev`）。本机运行路径见 [CURRENT-STATE](CURRENT-STATE.md)，早期构建记录保留原日期。

当前唯一基线和重启状态见 [CURRENT-STATE](CURRENT-STATE.md)。

更新：2026-10-15。构建入口为 `scripts/build.sh`，安装入口为 `scripts/install.sh`。当前实装版本及前缀统一读 [CURRENT-STATE](CURRENT-STATE.md)。新构建在独立源码/对象目录执行，并在 stage 内保存 `build-info.json`，包含工具版本、源码文件哈希、锁定依赖和目标前缀；输入文件构建期间变化会失败。构建成功不等同于所有应用或长期功耗达标。

## 环境与依赖

在 Debian arm64 chroot 内构建，先准备依赖：

```sh
apt-get update
apt-get install -y python3 git build-essential cmake autoconf automake libtool pkg-config \
  libglvnd-dev libvulkan-dev libx11-dev libx11-xcb-dev libdrm-dev \
  libxcb1-dev libxcb-dri3-dev libxcb-present-dev libxcb-sync-dev libxcb-xfixes0-dev libxcb-render0-dev
```

运行/诊断还需要系统 Mesa/Zink 和 Linux Vulkan loader；可选程序输入框使用 `zenity`，作者设备入口迁移使用 `desktop-file-utils`：

```sh
apt-get install -y libvulkan1 mesa-vulkan-drivers libgl1-mesa-dri \
  x11-utils coreutils zenity desktop-file-utils
```

应用本体及其 WebKitGTK 等依赖由应用安装渠道提供。

构建脚本使用 Linux PATH、`TMPDIR=/tmp`、明确的 `aarch64-linux-gnu` triplet，并清除继承的 preload/库搜索路径。它不使用作者旧主基线或 canary 目录。Android 原厂驱动通过运行时挂载提供，不复制到构建源码中。

## 固定依赖与隔离构建

在仓库中选择尚不存在的安装前缀：

```sh
bridge_prefix=/opt/pad7spro-gpu-my-candidate
bash scripts/build.sh --prefix "$bridge_prefix" --jobs 4
```

`--work /absolute/path` 可改变缓存/构建位置。前缀必须是 `/opt` 下的专用单级目录，排除 `.`、`..`；构建与安装必须使用同一前缀，因为 ICD 和动态库 RUNPATH 写入该路径。需要更换前缀时重新构建，不直接搬动已经构建好的安装目录。

`sources.lock.json` 固定 libhybris、WSI、Android headers 的 Git revision、项目补丁及关键修改文件哈希，同时固定修改版 bionic 的下载 URL 和 SHA-256。源码缓存位于 `build/sources`；每次构建在 `build/runs/build.*` 中导出独立源码并生成 stage，已有完整缓存可复用。

构建会检查 libhybris hook 的分配器边界，编译 sysvk、AHB wrapper、WSI、WebKit 策略组件和探针，安装通用入口/Trae 包装。stage 中移除 libhybris 的 Vulkan loader shim 及依赖它的测试产物，保留系统 Linux Vulkan loader；不能让它重新覆盖 `libvulkan.so`。

所有阶段成功后才输出 `BUILD_OK`。最终 stage 路径写入 `build/last-stage.txt`，或自定义工作目录的同名文件。构建只写工作目录，不覆盖已有安装或修改日常桌面入口。

## 安装完整前缀

```sh
bash scripts/install.sh "$(cat build/last-stage.txt)" "$bridge_prefix"
```

安装器检查核心库、WSI、ICD、bionic、WebKit 适配、三个探针以及 `gpu-run`、`gpu-launcher`、`trae-start`；检查 JSON/前缀，生成 SHA-256 文件清单和符号链接清单，拒绝越出树的符号链接。目标已存在时返回非零；成功后输出 `INSTALL_OK`。

| 安装内容 | 作用 |
|---|---|
| `lib/libsysvk.so`、libhybris/linker、`libhardware` | Linux Vulkan ICD → Android HAL/驱动 |
| `lib/libahb-wrapper.so*`、`android-override/libc.so` | AHB 公共 ABI 包装与固定 bionic 运行依赖 |
| `share/vulkan/icd.d/`、`share/vulkan/implicit_layer.d/` | 当前前缀的 ICD/WSI JSON 和呈现层 |
| `lib/libwebkit-gpu-policy.so` | 明确的 WebKit/CC Switch 硬件策略适配 |
| `bin/gpu-run`、`bin/gpu-launcher`、`bin/trae-start` | 通用命令、可选输入框、有限 Trae 启动容错 |
| `bin/probe-vulkan`、`bin/probe-ahb`、`bin/probe-present` | 设备提交/读回、AHB 往返、真实窗口呈现回归 |
| `sources.lock.json`、`install-manifest.json` | 依赖来源和安装文件清单 |

核心组件都在一个前缀内；当前实例不依赖旧 canary 库。基础安装不会创建系统链接、改应用图标或部署 APK。安装后先直接运行候选 `bin/gpu-run doctor/probe/ahb` 并完成实际呈现/应用验证，再按 [接入流程](setup.md)切换系统链接和迁移已有桌面。

## 源码与产物范围

- `src/` 下的桥接、策略和探针组件由本项目提供；许可证范围见项目对应文件及许可证说明。
- libhybris、WSI 和 Android headers 按固定上游源码构建，保留其许可证并应用项目补丁。
- 修改版 bionic 是固定上游二进制运行依赖，当前流程没有从 Android 整体源码重建它；不能声称全部依赖均在本仓库从源码生成。
- Android 原厂 Mali 驱动仍由用户固件提供，不包含在项目发布源码中。
- `patches/termux-x11/` 单独管理显示端补丁。桥接构建不会重建、签名或安装 APK；当前 X11 0001–0017 已通过空对象目录的完整构建，产物与进程身份见 CURRENT-STATE；跨设备复现仍未验收。

补丁可应用、构建/安装成功、GPU 设备提交成功、窗口像素正确和长期应用稳定是不同结论。更多验收范围见 [验证状态](development-status.md)、[验证方法](validation.md)和[功耗计划](benchmarks.md)。

2026-10-12 输入法修正包另外采用 Java/资源构建并保留已安装 APK 的四个原生库：锁定 d55f1b7 的源码 + popup 补丁 + `0003-ime-cursor-cancellation.patch`，使用本地 Gradle 9.3.1、AGP 9.1.0、compileSdk 36、buildTools 37.0.0 和 ARM aapt2/aidl；关闭新版 DSL 与 companion 生成，不启用 externalNativeBuild，将原 APK 的 `lib/*/libXlorie.so` 作为 jniLibs 输入，构建 `:lorie-app:assembleStandaloneDebug`。保持 minSdk 24、targetSdk 34、包名和 versionCode 15，用相同上游测试证书签名。原 APK 与修正包 native 内容及证书逐项比较后才安装；原 APK 保留在私有 build 目录。后来安装的 gpu-direct 包已保留 0002 的原生库，并拒绝不可用的光标几何请求。前端已生效；旧 server 的原生节拍要重开桌面才生效。完整状态以 CURRENT-STATE 为准。

### r3.4.2 显示效率候选

Linux 构建增加锁定 WSI 0008，独立目标 `/opt/pad7spro-gpu-r3.4.2-display`。X11 0004 在 popup、0002、0003 后应用；其中嵌套 xserver.patch 也必须应用到 gitlink `65d790bd208ec380b196eb98f144abb0b32e334d`。四 ABI 的 InitOutput.c、InitInput.c、renderer.cpp、present_execute.c、present_scmd.c 使用本地 NDK 28.2.13676358 和既有生成配置增量编译，present archive 使用私有副本，其余固定基线对象保留；cmdentrypoint 使用已有 0002 对象。每个 ABI 重新链接 libXlorie.so。

在当前已核验 gpu-direct APK 中只替换四个 native 库，保持 DEX/资源/manifest，16 KiB ZIP 对齐并使用相同上游测试证书 v2 签名。候选与原件均在 `build/r3.4.2-display-20261013`；该流程是原生增量构建，不是干净全量 Gradle/NDK 构建。顶层补丁和嵌套补丁已经锁定原始源码应用检查。详见 [交付记录](r3.4-display-efficiency.md)。

最新独立 r3.4.3 使用 WSI 0001–0009；r3.5 增加 0010。X11 0005 包含规范化的完整 gitlink patch，需整体应用到锁定 65d790b，再编译所有 Present 单元与三个 lorie 修改单元（四 ABI 各 13 个），不能混用旧私有结构的 archive。构建与安装路径及验收边界见 [r3.5](r3.5-efficiency.md)。

最终 r3.5 0007 改变共享状态布局，因此四 ABI 各重编全部六个 lorie.h 引用单元（InitOutput、InitInput、renderer、activity、clipboard、cmdentrypoint）及十个 Present 单元，共 16 个；禁止复用旧 cmdentrypoint 对象。Java/资源使用已重建 0006 的 Gradle APK，叠加校验后的四个新原生库，同签名与 16 KiB 对齐。完整补丁用独立导出目录的标准 patch --fuzz=0 验证，避免 git apply 在仓库子目录继承父仓库而跳过 diff--git 文件。


## 2026-10-15：固定源码的完整 X11 构建入口

`scripts/build-x11.py` 从本地 Git 缓存导出 sources.lock 指定提交及全部固定子模块，忽略缓存工作区的修改、`.cxx` 和未提交对象。依次校验/应用顶层与依赖补丁，从新的 native 对象目录编译，再使用这些库构建 Java/资源及 APK；不从已安装 APK 提取库。输出目录必须不存在，默认不安装、不切入口、不重启会话。

先准备含固定提交及子模块的 Git 缓存、JDK 21、可在构建主机运行的 Android SDK/NDK 和 Gradle。当前已验证 NDK 28.2.13676358、Gradle 9.3.1、AGP 9.1.0、compileSdk 36/buildTools 37，minSdk 24/targetSdk 34；ARM 主机使用的自定义 clang/aapt2/aidl 记录 SHA-256。这些工具的完整跨主机获取及新 rootfs 验证仍有缺口，不能宣称任意机器已可一键复现。

```sh
python3 scripts/build-x11.py \
  --source-cache build/sources/termux-x11 \
  --output build/my-x11-candidate \
  --sdk /opt/android-sdk \
  --gradle /absolute/path/to/gradle-9.3.1/bin/gradle
```

缓存可按 sources.lock 中的 Termux:X11 URL/commit 初始化并执行对应 `git submodule update --init --recursive`；脚本不会改缓存工作文件。Gradle 默认 `--offline`，缺少 Maven 依赖会明确失败；只有显式 `--allow-downloads` 才允许联网。`--native-only` 只编译 native 库，不需要 Gradle。

默认只构建 arm64-v8a；`--abis arm64-v8a,armeabi-v7a,x86,x86_64` 才包含四 ABI，不把单 ABI 产物叫 universal。`build-report.json` 记录提交、子模块、补丁、编译器/工具链和产物哈希；`dependency-artifacts.json` 记录已解析外部模块版本及对应缓存文件校验，可能包含未使用的 classifier；它是依赖溯源，不能冒充每个实际参与构建的文件清单。版本名/BuildConfig 使用固定 X11 提交，不继承外层仓库 HEAD 或构建日期。APK 校验签名和 16 KiB ZIP 对齐，不承诺字节级可复现。

默认 Android versionName 读取锁定清单的 `termux_x11.version_name`。r3.7 配套构建为 `1.03.01-d55f1b7-gpu-r3.6-argb1`。开发构建仍可指定 `--version-name`。同时生成的 `x11-companion/` 含同源 loader、两个 CLI 包装和 SHA256.json，供 Termux 配置工具校验。默认构建 arm64-v8a，使用上游公开测试证书。

使用已校验的 X11 构建生成 r3.7 归档。输出目录须为新目录。

```sh
python3 scripts/package-release.py --x11-build build/my-x11-candidate \
  --output build/my-r3.7-delivery
```

工具核对 X11 内部版本、补丁、APK、原生源码及 companion 哈希。输出含 Termux 安装包、X11 对应源码归档、构建与依赖报告、工作树源码清单、`release.json` 和 `SHA256SUMS`。Linux 前缀通过本页的构建步骤生成。

只调整 Java/打包时，可显式 `--reuse-native-build /path/to/prior-output`；脚本核对旧产物与新导出 native 源码、编译器/工具链、补丁和库哈希，拒绝不匹配的复用，并在报告区分 fresh 与 verified reuse。修改 native 源码或工具链后重新从空对象目录编译。


## r3.6 Linux 候选（2026-11-25）

本机独立候选使用：

```sh
bash scripts/build.sh --prefix /opt/pad7spro-gpu-r36-20261125 \
  --work "$PWD/build/r3.6-linux-20261125" --jobs 4
bash scripts/install.sh "$(cat build/r3.6-linux-20261125/last-stage.txt)" \
  /opt/pad7spro-gpu-r36-20261125
```

该路径仅用于本机候选复现，不是所有设备通用固定路径。构建期间应保持独立 work 目录；目标前缀不可已存在。证据与哈希见 `evidence/r3.6-linux-candidate-20261125.json`。不要把 prefix 直接改名；RUNPATH、ICD 和 manifest 均在构建时固定。该候选没有激活生产入口。
