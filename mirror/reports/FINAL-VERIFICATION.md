# STNetListen 完整镜像最终验收报告

- 生成时间（UTC）：2026-12-31 19:52:59 UTC
- 上游：https://github.com/zhenlintie/STNetListen
- 镜像：https://github.com/Xihuan520/STNetListen
- 离线归档 Release：[mirror-nightly-20261231](https://github.com/Xihuan520/STNetListen/releases/tag/mirror-nightly-20261231)（预发布）

## 1. 结论

✅ 全部通过：上游分支均为目标分支祖先（镜像文档/报告提交为快进追加），Release 资产已逐个下载并通过 SHA256 校验。


## 2. Git 引用与历史

- 上游 master：`c137185218e7fad4928593a5f5f0bfadf2ff36b5`
- 目标 master（含镜像文档提交）：`52e56d9e7d82f8fdeb0bcb3d9955fd7cc44a993c`
- 上游历史为目标祖先：**是**（镜像文档/报告提交为快进追加）
- 分支/标签问题数：**0**（分支按祖先关系校验，标签按不可变 SHA 校验）
- 无 tag、无 PR 引用、无子模块；完整远端引用见 `attachment-fetch-report.json`。

## 3. 元数据与附件

| 项目 | 结果 |
|---|---:|
| 提交数 / 受版本控制文件 | 7 / 19 |
| Issue / PR | 0 / 0 |
| Release / 上游 Release 附件 | 0 / 0 |
| 仓库内二进制 | 1：`screenshot.PNG`（已复制并校验） |
| 外链取证 | 3 条，均 HTTP 200 |
| Wiki / Pages | 不存在 / 不存在 |

## 4. Release 资产（首批）回拉校验

| 资产 | 远端大小 | 下载大小 | SHA256 | 结果 |
|---|---:|---:|---|:--:|
| `SHA256SUMS-20261231-194625.txt` | 243 | 243 | `9b984625a15b5de6b59986e00996863bfdd695a121552276d45c7b611731d909` | ✅ |
| `SHA256SUMS.txt` | 243 | 243 | `9b984625a15b5de6b59986e00996863bfdd695a121552276d45c7b611731d909` | ✅ |
| `STNetListen-FINAL-VERIFICATION.json` | 8302 | 8302 | `3cb66d4ac454a4c6233ebf88b9b6f790f6e3cb088225ea9120bb91dcdd528084` | ✅ |
| `STNetListen-FINAL-VERIFICATION.md` | 4030 | 4030 | `90aba149884d0dbb7c7cc4957313956ebbb72a2f4340b21bf7a3e30c59232458` | ✅ |
| `STNetListen-SHA256SUMS-20261231-194954-v2.txt` | 1547 | 1547 | `84684add3f2294ebdfa865962f82761b1aac7fbbbaa96c1f5ae3c2c4bd515399` | ✅ |
| `STNetListen-SHA256SUMS.txt` | 2071 | 2071 | `18bea343c8307a6337cb13993a41d8b701b5c4d7c8b1409bb592c02061b41e2f` | ✅ |
| `STNetListen-all-refs-20261231-194625.bundle` | 58922 | 58922 | `c739a08ab4187617e2cdd1ac9a2c7bc3ec3b285ec0bf20bcaf9a7e56435a2ec5` | ✅ |
| `STNetListen-all-refs-20261231-194954.bundle` | 63358 | 63358 | `22e7c4f15c4abf25f593418bd4d659de7f03b68949e6ef75a013a2f442ba4f13` | ✅ |
| `STNetListen-all-refs-20261231-195159.bundle` | 64766 | 64766 | `8d09cb7de628fc2cb305f0a9506da15c132f09ef6227468bb12d1bd1296674af` | ✅ |
| `STNetListen-attachment-fetch-report.json` | 3418 | 3418 | `8a8f314247f56ea8dea4a14967e319038679ee17c5f6570f3e809cbf2fe14692` | ✅ |
| `STNetListen-attachment-report.md` | 2691 | 2691 | `f28367fa2214f5b4749f53f2dda663ad0a3c7babe5daec490423008c2bad4b5a` | ✅ |
| `STNetListen-commit-history.json` | 1350 | 1350 | `2253ce27795f7569cdcc2597c33d69dd49c43c3e4923d77f5e421f861c68c333` | ✅ |
| `STNetListen-external-url-fetch.json` | 1703 | 1703 | `5c9410bbd99b91d0e21df7c675e76f8009c50f545060b33d1ab6451a90e62f93` | ✅ |
| `STNetListen-mirror-metadata-20261231-194625.tar.gz` | 44154 | 44154 | `2b5139dc921c825878ca704a1f22ea04ed9c2d4d2c736164869762be0dc802c1` | ✅ |
| `STNetListen-mirror-metadata-20261231-194954.tar.gz` | 46408 | 46408 | `b8b29f1b8b41302d62a3b9a454b7fda212cffc5811db82f6445d362ecb5ee7ca` | ✅ |
| `STNetListen-mirror-metadata-20261231-195159.tar.gz` | 46763 | 46763 | `256d6cf8295b04311c8e98a503cb255ceae2c06b3f733f1cd046b7491d6cb858` | ✅ |
| `STNetListen-screenshot.PNG` | 13306 | 13306 | `84dd01eee4ab7dbc744f7f3a465c5588c498e7eeb203b5728702188e16a80737` | ✅ |
| `STNetListen-source-c137185.tar.gz` | 19987 | 19987 | `f2376da80a27c891428deb0d8fc912b116aff2682629adff4c67ac1e7deb5a1b` | ✅ |
| `STNetListen-tracked-files-manifest.json` | 6380 | 6380 | `4c6ea3134d2dec7a397bdd9f2a796467e08072531a7857e870e68d9ac6131b5a` | ✅ |
| `UPLOAD-CHECK-20261231-194954-v2.txt` | 1146 | 1146 | `f5b85e6f7eb3dd8af21ca2727bfe4f389fa2e68c0c51839371ad653280de5991` | ✅ |
| `UPLOAD-CHECK.txt` | 1360 | 1360 | `350fec32831131f080bb3c367d8a0c75b619c00092e7643937673de59e67f2f5` | ✅ |
| `archive-SHA256SUMS.txt` | 243 | 243 | `9b984625a15b5de6b59986e00996863bfdd695a121552276d45c7b611731d909` | ✅ |

## 5. 离线复跑

```bash
cd /home/user/stnetlisten-mirror-20270101
bash mirror/scripts/run.sh
git --git-dir=bare bundle verify <最新 STNetListen-all-refs-*.bundle>
cd release-assets && sha256sum -c STNetListen-SHA256SUMS.txt
```

说明：第二版 bundle/元数据包、综合校验和与最终全量下载验收日志 `UPLOAD-CHECK.txt` 为后续追加资产；历史版本资产全部保留，未做删除或强制覆盖源码引用。

> 勘误（2026-12-31 19:56 UTC）：早期自动校验曾因未指定 Git 工作目录，把 `merge-base` 的“不在仓库内”错误误记为祖先关系不成立；已用远端 SHA 在镜像工作树复核，结论为通过。详见 JSON 的 `correction_note`。
