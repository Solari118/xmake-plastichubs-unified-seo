# YAML 校验环境 / YAML validation runtime

使用项目内安装的 PyYAML 6.0.3 验证扩展。依赖固定在 `requirements.lock`，路径由 `config/validation-runtime.json` 解析。

The extension validator uses project-local PyYAML 6.0.3. The version is pinned in `requirements.lock` and the path is resolved by `config/validation-runtime.json`.

```powershell
python -m pip install -r requirements.lock --target .runtime/validation-deps
python extensions/agentic-seo/scripts/validate_extension.py --project-root .
```

成功输出 `PASS_STRUCTURAL` 和 `YAML_PARSE_PASS`。解析失败或缺依赖会返回非零状态。

Successful runs report `PASS_STRUCTURAL` and `YAML_PARSE_PASS`. Missing dependencies and parse errors return a nonzero exit status.
