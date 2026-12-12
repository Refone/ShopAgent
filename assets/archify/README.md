# ShopAgent 架构图

`shopagent-architecture.json` 是 Archify 的架构图源文件，`shopagent-architecture.html` 由它生成。在本目录执行：

```bash
# 校验 JSON
node /Users/refone/.agents/skills/archify/bin/archify.mjs validate architecture shopagent-architecture.json --quality showcase --json

# 重新生成 HTML（输出路径可替换）
node /Users/refone/.agents/skills/archify/bin/archify.mjs deliver architecture shopagent-architecture.json shopagent-architecture.html --quality showcase --json
```

需要 PNG/SVG 等其他格式时，打开生成的 HTML，使用右上角的“导出”。
