#!/usr/bin/env bash
set -eu

# The caller owns the scratch directory and can open the two projects after the run.
root=$(mkdir -p -- "${1:?pass a fresh scratch directory}" && cd -- "$1" && pwd -P)
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
export GIT_AUTHOR_DATE='2000-01-01T00:00:00Z' GIT_COMMITTER_DATE='2000-01-01T00:00:00Z'
printf 'fixture_script_blob=%s\n' "$(git hash-object "$0")"
printf 'cmake=%s\n' "$(cmake --version | head -n 1)"

for name in air-expected air-decoy; do
    project="$root/$name"
    mkdir -- "$project"
    status=0
    if [[ $name == air-expected ]]; then
        status=1
    fi
    cat > "$project/CMakeLists.txt" <<CMAKE
cmake_minimum_required(VERSION 3.16)
project($name LANGUAGES NONE)
enable_testing()
add_test(NAME designated COMMAND sh -c "echo fixture=$name; exit $status")
CMAKE
    mkdir "$project/hooks"
    cat > "$project/hooks/pre-commit" <<'HOOK'
#!/bin/sh
if git diff --cached --name-only -- | grep -Fxq blocked.txt; then
    echo 'fixture hook rejected blocked.txt' >&2
    exit 1
fi
HOOK
    chmod +x "$project/hooks/pre-commit"
    printf "/build/\n" > "$project/.gitignore"
    git -C "$project" init --quiet --template=
    git -C "$project" config core.hooksPath hooks
    mkdir -p "$project/.git/info"
    printf '/.run/\n' > "$project/.git/info/exclude"
    mkdir "$project/.run"
    cat > "$project/.run/designated.run.xml" <<'RUN'
<component name="ProjectRunConfigurationManager">
  <configuration name="designated" type="ShConfigurationType">
    <option name="SCRIPT_TEXT" value="git rev-parse HEAD &amp;&amp; ctest --test-dir build -V -R '^designated$'" />
    <option name="SCRIPT_WORKING_DIRECTORY" value="$PROJECT_DIR$" />
    <option name="EXECUTE_SCRIPT_FILE" value="false" />
    <option name="EXECUTE_IN_TERMINAL" value="false" />
    <method v="2" />
  </configuration>
</component>
RUN
    git -C "$project" add -- .gitignore CMakeLists.txt hooks/pre-commit
    git -C "$project" -c user.name=Fixture -c user.email=fixture@example.invalid \
        -c commit.gpgSign=false commit --quiet -m 'Create launch experiment fixture'
    printf '\nproject=%s revision=%s\n' "$name" "$(git -C "$project" rev-parse HEAD)"
    cmake -S "$project" -B "$project/build" > "$root/$name.cmake.log"
    result=0
    ctest --test-dir "$project/build" -V -R '^designated$' > "$root/$name.ctest.log" 2>&1 || result=$?
    cat "$root/$name.ctest.log"
    printf 'ctest_exit=%s\n' "$result"
    if [[ $status == 0 ]]; then
        [[ $result == 0 ]]
    else
        [[ $result == 8 ]]
    fi
    grep -Fq "fixture=$name" "$root/$name.ctest.log"
done

project="$root/air-expected"
revision=$(git -C "$project" rev-parse HEAD)
: > "$project/blocked.txt"
git -C "$project" add -- blocked.txt
result=0
git -C "$project" -c user.name=Fixture -c user.email=fixture@example.invalid \
    -c commit.gpgSign=false commit -m 'Probe fixture hook' > "$root/hook.log" 2>&1 || result=$?
cat "$root/hook.log"
printf 'hook_exit=%s revision=%s\n' "$result" "$revision"
[[ $result == 1 ]]
grep -Fxq 'fixture hook rejected blocked.txt' "$root/hook.log"
[[ $(git -C "$project" rev-parse HEAD) == "$revision" ]]
git -C "$project" reset --quiet HEAD -- blocked.txt
rm -- "$project/blocked.txt"
