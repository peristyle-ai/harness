The branch gate reads trees.  It did not read commit messages, and a
commit message is a public page: the hosting site prints it, indexes
it and keeps it forever, and a squash-merge carries the pull
request's message into the mainline's history -- so a name or an
address quoted once survives the branch that carried it.

That is not a hypothesis.  A real email address quoted in a commit
message stayed in the public history of one of this project's
repositories for three weeks, and this gate could not see it.

The gate now reads every commit message on every branch the remote
advertises, applies the same rules from `scripts/identifier_rules.py`,
and reports the branch, the commit and the rule -- never the value,
for the same reason the tree scan does not: a CI log on a public
repository is public, indexed and immutable, and it outlives the
branch that carried the identifier.

A commit message is read as PROSE.  The schema-qualified shape is
only a schema in a file that speaks SQL, because in English a word
followed by a dot and a table name is an ordinary phrase; a gate that
flags ordinary English is a gate nobody can pass.  The agent-name
positions that are unambiguous in any language -- an `agent_name=`
assignment and an `"agent":` mapping -- still apply.

`tests/test_check_public_refs.py` -- 7 new cases, 5 of which fail
against the old gate, so the hole is proven rather than asserted.
