#!/usr/bin/env bats

@test "greets in capitals" {
	run bash -c 'echo "hello world"'
	[ "$output" = "HELLO WORLD" ]
}

@test "needs a printer" {
	skip "no printer here"
}
