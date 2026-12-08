# 分发验证（2026-12-08）

在独立安装目录执行，不覆盖原作者本机 skills。

| 检查 | 结果 |
|---|---|
| 825 个分发文件的 SHA-256 | 通过 |
| 8 个 skills 安装与路径替换 | 通过 |
| 166 个 Python 文件语法解析 | 通过 |
| package/test_package_route_v2.py | 1 项通过，内部路由断言 passed |
| tongdui/test_tongdui_asset_harness.py | 28 项通过 |
| 单店、通兑 harness --help | 可启动 |
| 常见令牌/私钥模式扫描 | 未发现匹配项；不等同完整安全审计 |

未执行所有历史测试，未使用业务 PDF/图包生成端到端海报，未验证其他操作系统或全部字体授权。历史测试中引用原作者项目文件的部分需要自行提供 fixture。这里的测试通过不替代每次海报生成的规范诊断、视觉检查和 PNG deliveryStatus 门禁。

不再分发 touring-hero 和 hotel-poster-public-area；此前 Touring 测试结果不作为本版本的能力声明。涉及外部 Touring 依赖的任务仍需另行安装，相关门禁不豁免。
