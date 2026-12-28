#!/bin/bash
# 在 unityci/editor 镜像里跑：用 Unity 账号领一个 Personal 授权，打出 macOS 测试版，再把授权还回去。
# 不用 .ulf 文件：Hub 里生成的那种绑定在生成它的电脑上，换到这里会报 Machine bindings don't match。
set -uo pipefail
if [ -z "${UNITY_EMAIL:-}" ] || [ -z "${UNITY_PASSWORD:-}" ]; then echo "仓库里还没有 UNITY_EMAIL、UNITY_PASSWORD 两个 secret" >&2; exit 2; fi
CLIENT="$(find / -name Unity.Licensing.Client -type f -not -path '/proc/*' 2>/dev/null | head -1)"
trap '"$CLIENT" --deactivate-all >/dev/null 2>&1; chmod -R a+rwX build game/Library 2>/dev/null' EXIT
"$CLIENT" --activate-all --include-personal --username "$UNITY_EMAIL" --password "$UNITY_PASSWORD" 2>&1 | grep -iE "status|seat|error|code" || true
unity-editor -quit -projectPath game -buildTarget StandaloneOSX -executeMethod SystemPrompt.EditorTools.BuildTools.BuildE2E \
  -buildOutput "$PWD/build/SystemPromptE2E.app" -logFile build.log
CODE=$?
grep -E "error CS|Build Finished|BuildFailedException|构建(完成|失败)" build.log | sort -u | head -40
[ $CODE -eq 0 ] || tail -60 build.log
exit $CODE
