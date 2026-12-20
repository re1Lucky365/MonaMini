#!/bin/zsh
# Uses the Pi's own CLI logins. No Mac credentials are copied.
printf '\033]0;Mona • Agent sign-in\007'
print -r -- '  MONA     /     Sign in on the Pi'
print -r -- '  Sign in here once per provider. You can skip either and reopen this file later.'
print -r -- '  Use the links from the CLIs below. Keep codes private.'
print
for agent in Codex Claude; do
    if [[ $agent == Codex ]]; then
      statuscmd='codex login status'
      login='codex login --device-auth'
    else
      statuscmd='claude auth status --json'
      login='claude auth login'
    fi
    if ssh -o BatchMode=yes -o ConnectTimeout=7 "${MONA_SSH_HOST:?Set MONA_SSH_HOST to your SSH alias}" 'export PATH=$HOME/.local/bin:$PATH; '"$statuscmd"' >/dev/null 2>&1'; then
      print -r -- "  ✓ $agent signed in"
      continue
    fi
    print -n -- "  $agent    Press Return to sign in, or s to skip     "
    read -r choice || exit 1
    [[ "$choice" == [sS]* ]] && continue
    ssh -o BatchMode=yes -tt "${MONA_SSH_HOST:?Set MONA_SSH_HOST to your SSH alias}" 'export PATH=$HOME/.local/bin:$PATH; '"$login"
    print
done
print -r -- '  Done. Your Pi checks for new sign-ins automatically. You can close this window.'
