#!/usr/bin/env bash
# Dec 27, 2026: the last step of "Update markets". Saves this run's data files, then writes the numbers into the NEWEST pages.
# Before, a run that started before a page edit put its own older copy of the page back on top of the edit
# (James's "world events" button text was undone that way). The data files (already "git add"ed) still win over older ones.
main() {
  local P="index.html gap-scanner.html expiry-returns.html" a b i
  a=$(grep -o 'card\.jpg?v=[0-9A-Za-z]*' index.html | head -1); b=$(grep -o 'card-gaps\.jpg?v=[0-9A-Za-z]*' gap-scanner.html | head -1)   # this run's share pictures (make_card.py)
  git reset -q -- $P; git checkout -q -- $P
  git checkout -q -- alpha_live.json      # Dec 30: alpha_books.py cleans it for one run only. The Chromebook's own file stays as it was
  python3 desk_log.py || true; [ -f desk_log.json ] && git add desk_log.json      # Dec 29: one line per update, for the dial at the top of the homepage
  git diff --cached --quiet || git commit -q -m "Update markets"
  for i in 1 2 3 4; do
    git pull --rebase -X theirs -q || { git rebase --abort 2>/dev/null; sleep 5; continue; }      # data: keep this run's fresher files
    node bake.js || true
    [ -n "$a" ] && sed -i "s/card\.jpg?v=[0-9A-Za-z]*/$a/g" index.html
    [ -n "$b" ] && sed -i "s/card-gaps\.jpg?v=[0-9A-Za-z]*/$b/g" gap-scanner.html
    git add $P; local page=0; git diff --cached --quiet || { git commit -q -m "Update markets: numbers in the pages"; page=1; }
    git push -q && return 0
    [ $page = 1 ] && git reset -q --hard HEAD~1      # someone pushed meanwhile: take the newest pages and write the numbers again
    sleep 3
  done
  return 1
}
main "$@"; exit $?
