# KTV 曲库（麦动 KTV 同步源码拷贝）

按用户 2026-12-23 令，从 https://github.com/ktv668899/maidong-ktv 拷贝 KTV 曲库相关文件到本仓库。

- 源仓提交：`0d055e6f713632329359ff648e6333b9d3774591`（master）
- 拷贝文件：`MuseDbSync.kt`（官方曲库同步）、`MuseDatabase.kt`（曲库 SQLite 访问）、`AppPaths.kt`、`MiliLog.kt`、`catalog.sample.json`、`LICENSE`
- 原始路径：`app/src/main/java/com/local/ktv/`（LICENSE 与 catalog.sample.json 在源仓根目录）

说明：源仓内没有曲库数据库文件本体。曲库由官方 Muse 服务同步下发
（`mconn.cherryonline.cn` 的 `mls-api/v1/sqlite/sync`，压缩包约 430MB、解压约 965MB），
本地落地为 SQLite 后离线浏览；本目录拷贝的是同步与访问源码，不是演员库，
也不含歌曲/MV 内容。许可见 `LICENSE`：免费公开源码、禁止营利性使用，
二次分发保留协议与原作者信息，衍生版本同样免费开源禁止商用。
