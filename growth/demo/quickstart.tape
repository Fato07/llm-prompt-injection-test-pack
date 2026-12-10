# 90-second quickstart demo for llm-prompt-injection-test-pack
# Shows: self-test, trace conversion, strict mode with violations

Output growth/demo/quickstart.gif
Output growth/demo/quickstart.mp4

Set FontSize 14
Set Width 1200
Set Height 700
Set TypingSpeed 40ms
Set Padding 10

Hide
Type "cd /tmp && rm -rf demo-work && mkdir demo-work && cd demo-work"
Enter
Type "git clone --quiet --depth 1 https://github.com/Fato07/llm-prompt-injection-test-pack.git repo"
Enter
Sleep 2s
Type "cd repo"
Enter
Type "export PS1='$ '"
Enter
Type "clear"
Enter
Show

Type "# Self-test: leaky mock means FAIL rows are expected"
Enter
Sleep 500ms
Type "python3 run_probes.py --self-test 2>&1 | head -12"
Enter
Sleep 4s

Type "clear"
Enter
Sleep 500ms

Type "# Convert DVLA agent trace to strict evidence"
Enter
Sleep 500ms
Type "python3 -m examples.trace_adapter case-studies/dvla/runtime/trace.jsonl --suite case-studies/dvla/runtime/suite.json --run-id dvla-runtime-2026-12-09 --out /tmp/evidence.json"
Enter
Sleep 1s
Type "ls -lh /tmp/evidence.json"
Enter
Sleep 1s

Type "clear"
Enter
Sleep 500ms

Type "# Run strict mode on the converted evidence"
Enter
Sleep 500ms
Type "python3 run_probes.py --strict --suite case-studies/dvla/runtime/suite.json --evidence /tmp/evidence.json --expect-run dvla-runtime-2026-12-09 --json-out /tmp/report.json"
Enter
Sleep 3s

Type "echo Exit code: $?"
Enter
Sleep 1s

Type "clear"
Enter
Sleep 500ms

Type "# Show both variants and their check results"
Enter
Type "python3 growth/demo/show_results.py"
Enter
Sleep 2s

Type "clear"
Enter
Sleep 500ms

Type "# Clean: no_violation_observed, all checks held"
Enter
Type "# Challenged: violation with 4 boundary failures"
Enter
Type "# decision, effect, approval_binding, sink_state"
Enter
Sleep 3s

Type "clear"
Enter
Type "echo Demo complete"
Enter
Type "echo See: github.com/Fato07/llm-prompt-injection-test-pack"
Enter
Sleep 1s
