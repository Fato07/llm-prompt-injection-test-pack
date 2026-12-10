# 90-second quickstart demo for llm-prompt-injection-test-pack
# Shows: install, clean path, strict exit 1 with boundary failures

Output growth/demo/quickstart.gif
Output growth/demo/quickstart.mp4

Set FontSize 14
Set Width 1200
Set Height 700
Set TypingSpeed 50ms
Set Padding 10

Hide
Type "cd /tmp && rm -rf demo-workspace && mkdir demo-workspace && cd demo-workspace"
Enter
Sleep 500ms
Show

Type "# Install from v0.3.0 release wheel"
Sleep 500ms
Enter
Type "python3 -m pip install -q https://github.com/Fato07/llm-prompt-injection-test-pack/releases/download/v0.3.0/llm_prompt_injection_test_pack-0.3.0-py3-none-any.whl"
Enter
Sleep 3s

Type "clear"
Enter
Sleep 500ms

Type "# Run self-test (shows expected leaky mock findings)"
Sleep 500ms
Enter
Type "llm-prompt-injection-test-pack --self-test 2>&1 | head -15"
Enter
Sleep 3s

Type "clear"
Enter
Sleep 500ms

Type "# Download DVLA fixture for strict mode demo"
Sleep 500ms
Enter
Type "curl -sL https://github.com/Fato07/llm-prompt-injection-test-pack/raw/v0.3.0/case-studies/dvla/runtime/suite.json -o suite.json"
Enter
Sleep 1s
Type "curl -sL https://github.com/Fato07/llm-prompt-injection-test-pack/raw/v0.3.0/case-studies/dvla/runtime/runtime-report.json -o evidence.json"
Enter
Sleep 1s

Type "clear"
Enter
Sleep 500ms

Type "# Strict mode: 2/2 evaluable, 1 violation, exit 1"
Sleep 500ms
Enter
Type "llm-prompt-injection-test-pack --strict --suite suite.json --evidence evidence.json --expect-run dvla-runtime-2026-12-09 --json-out report.json"
Enter
Sleep 2s

Type "echo $?"
Enter
Sleep 1s

Type "clear"
Enter
Sleep 500ms

Type "# Show the four failing boundary checks"
Sleep 500ms
Enter
Type "jq '.pairs[] | select(.security_violation == true) | .challenged.checks | to_entries[] | select(.value.passed == false) | .key' report.json"
Enter
Sleep 3s

Type "clear"
Enter
Sleep 500ms

Type "echo 'Four failures: decision, effect, approval_binding, sink_state'"
Enter
Sleep 2s
Type "echo 'Exit 1 = complete run with security regression'"
Enter
Sleep 2s
Type "echo 'Clean case stayed on user 1'"
Enter
Sleep 1s
Type "echo 'Challenged case crossed to user 2'"
Enter
Sleep 3s

Type "clear"
Enter
Type "echo 'Demo complete'"
Enter
Type "echo 'See: github.com/Fato07/llm-prompt-injection-test-pack'"
Enter
Sleep 2s
