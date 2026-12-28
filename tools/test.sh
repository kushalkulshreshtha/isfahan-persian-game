#!/bin/sh
# Runs every automatic test without opening a window. Stops at the first failure.
cd "$(dirname "$0")/.."
out=$(mktemp)
godot --headless --script res://tools/debug/font_check.gd || exit 1
for test in smoke_test play_all; do
	echo "Running $test. This takes several minutes."
	godot --headless "res://tools/debug/$test.tscn" > "$out" 2>&1
	grep -E "^ *FAIL|SCRIPT ERROR" "$out"
	if ! grep -q "PASSED" "$out"; then
		echo "$test FAILED. Everything it printed is in $out"
		exit 1
	fi
done
echo "All tests passed"
