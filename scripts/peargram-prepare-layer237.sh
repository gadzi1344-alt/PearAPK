#!/usr/bin/env bash
# Prepare the experimental Layer 237 source tree using the real O11 release.
# Never build/sign if a merge conflict or identity check remains unresolved.
set -euo pipefail
UPSTREAM=93aef4e249ed99b82ff90fa07b2c16297be87756
BASE=8676c6fcb1a618153734271807c24032c355f9d5
mkdir -p "${RUNNER_TEMP}/peargram-layer237"
report="${RUNNER_TEMP}/peargram-layer237/merge-report.txt"
git config user.name "PearGram CI"
git config user.email "ci@peargram.invalid"
git fetch --no-tags https://github.com/owpengram/owpengram-android-client.git "$UPSTREAM"
test "$(git rev-parse FETCH_HEAD)" = "$UPSTREAM"
git merge-base --is-ancestor "$BASE" HEAD
git merge-base --is-ancestor "$BASE" "$UPSTREAM"
if ! git -c merge.conflictStyle=diff3 merge --no-ff --no-commit "$UPSTREAM"; then
    test -n "$(git diff --name-only --diff-filter=U)" || exit 1
fi

# Adopt the new upstream application version, retain PearGram's Android package,
# and keep actual signing properties in GitHub Secrets rather than source.
git show "$UPSTREAM:gradle.properties" > gradle.properties
python3 - <<'PY'
from pathlib import Path
import re
p=Path("gradle.properties")
s=p.read_text()
s,n=re.subn(r"^APP_PACKAGE=.*$", "APP_PACKAGE=com.peargram.messenger", s, flags=re.M)
assert n==1
s=re.sub(r"^RELEASE_(KEY_PASSWORD|STORE_PASSWORD|KEY_ALIAS)=.*\n?", "", s, flags=re.M)
assert re.search(r"^APP_VERSION_CODE=7421$",s,re.M)
assert re.search(r"^APP_VERSION_NAME=13\.4\.6$",s,re.M)
p.write_text(s)
PY
git add gradle.properties

# Resolve only presentation resources where it is safe to regenerate branding from
# the new upstream resources. All Java/native conflicts require an actual review.
python3 - <<'PY'
from pathlib import Path
import re, subprocess, xml.etree.ElementTree as ET
unmerged=subprocess.check_output(["git","diff","--name-only","--diff-filter=U"],text=True).splitlines()
res="TMessagesProj/src/main/res/"
for name in unmerged:
    if re.fullmatch(re.escape(res)+r"values(?:-[^/]+)?/strings\.xml", name):
        s=subprocess.check_output(["git","show",":3:"+name],text=True)
        s=s.replace("https://t.me/OwpenGramTips","https://pear-me.duckdns.org/").replace("OwpenGram","PearGram")
        if name==res+"values/strings.xml":
            s=re.sub(r'<string name="AskAQuestionInfo">.*?</string>', '<string name="AskAQuestionInfo">Visit the PearGram website for help with your account or the app.</string>',s,flags=re.S)
            s=s.replace('https://telegram.org/faq</string>','https://pear-me.duckdns.org/</string>')
            if 'name="PearGramSupport"' not in s:
                s=s.replace("</resources>",'    <string name="PearGramSupport">PearGram Support</string>\n</resources>')
        if name==res+"values-ru/strings.xml" and 'name="PearGramSupport"' not in s:
            s=s.replace("</resources>",'    <string name="PearGramSupport">Поддержка PearGram</string>\n</resources>')
        ET.fromstring(s)
        Path(name).write_text(s)
        subprocess.check_call(["git","add",name])
    elif name.startswith(res+"mipmap-") or name.startswith("TMessagesProj_AppStandalone/src/main/res/mipmap-") or name in (
        res+"drawable-nodpi/peargram_logo.png",res+"drawable-nodpi/server_owpengram.png",res+"drawable/icon_background_sa.xml",res+"values/ic_launcher_background.xml"):
        subprocess.check_call(["git","checkout","--ours","--",name])
        subprocess.check_call(["git","add",name])
PY
# Apply the manually reviewed four-file resolution only to the exact conflict inputs.
python3 - <<'PY'
from pathlib import Path
import json, subprocess
manifest=json.loads(Path("scripts/peargram-layer237-reviewed.json").read_text())
patch="scripts/peargram-layer237-reviewed.patch"
unmerged=set(subprocess.check_output(["git","diff","--name-only","--diff-filter=U"],text=True).splitlines())
expected={e["path"] for e in manifest}
assert expected <= unmerged, (expected, unmerged)
for e in manifest:
    name=e["path"]
    for stage,key in [(1,"base"),(2,"ours"),(3,"upstream")]:
        actual=subprocess.check_output(["git","rev-parse",f":{stage}:{name}"],text=True).strip()
        assert actual==e[key], (name,key,actual)
    subprocess.check_call(["git","checkout","--theirs","--",name])
subprocess.check_call(["git","apply","--check",patch])
subprocess.check_call(["git","apply",patch])
for e in manifest:
    name=e["path"]
    actual=subprocess.check_output(["git","hash-object",name],text=True).strip()
    assert actual==e["resolved"], (name,actual)
    subprocess.check_call(["git","add",name])
    print("Reviewed resolution:",name)
PY
{
    echo "Upstream: $UPSTREAM (O11)"
    echo "Unresolved source paths:"
    git diff --name-only --diff-filter=U
} | tee "$report"
if test -n "$(git diff --name-only --diff-filter=U)"; then
    echo "::error::Manual integration needed; APK signing has not started."
    exit 1
fi
# Apply the photo and wearable gift regression fixes after the reviewed O11 merge.
python3 scripts/peargram-layer237-regressions.py | tee -a "$report"
git add TMessagesProj/src/main/java/org/telegram/messenger/{FileLoader,ImageLocation,MessagesController,SendMessagesHelper}.java TMessagesProj/src/main/java/org/telegram/ui/{ChatActivity,IntroActivity,ProfileActivity}.java TMessagesProj/src/main/res/drawable/peargram_login_mark.xml
# Add independent verification and wearable-status slots after the O11 fixes.
python3 scripts/peargram-layer237-badges.py | tee -a "$report"
python3 scripts/peargram-layer237-bundled-badges.py | tee -a "$report"
python3 scripts/peargram-layer237-paid-calls.py | tee -a "$report"
python3 scripts/peargram-layer237-nft-stability.py | tee -a "$report"
git add TMessagesProj/src/main/java/org/telegram/messenger/MessagesStorage.java TMessagesProj/src/main/java/org/telegram/ui/ChatActivity.java
git add TMessagesProj/src/main/java/org/telegram/ui/Components/Reactions/ChatCustomReactionsEditActivity.java TMessagesProj/src/main/java/org/telegram/messenger/MessagesController.java TMessagesProj/src/main/java/org/telegram/messenger/voip/VoIPPreNotificationService.java TMessagesProj/src/main/java/org/telegram/ui/Stars/{StarsController,StarsReactionsSheet}.java
sed -i 's/^APP_VERSION_CODE=7421$/APP_VERSION_CODE=7426/' gradle.properties
grep -qx 'APP_VERSION_CODE=7426' gradle.properties
git add -f TMessagesProj/src/main/res/raw/pear_{major,hold,official}_bundled.tgs TMessagesProj/src/main/res/drawable/pear_{major,hold,official}_bundled.xml
git add gradle.properties TMessagesProj/src/main/java/org/telegram/ui/ActionBar/SimpleTextView.java TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java TMessagesProj/src/main/java/org/telegram/ui/Components/ChatAvatarContainer.java TMessagesProj/src/main/java/org/telegram/ui/Cells/DialogCell.java TMessagesProj/src/main/java/org/telegram/ui/Cells/UserCell.java TMessagesProj/src/main/java/org/telegram/ui/Components/AnimatedEmojiDrawable.java
# Wire the virtual ledger only after the pinned O11 merge to avoid conflicts.
python3 - <<'PY'
from pathlib import Path
base=Path("TMessagesProj/src/main/java/org/telegram/ui")
for name in ("DialogsActivity.java","SettingsActivity.java"):
    p=base/name
    text=p.read_text()
    old="new WalletActivity()"
    assert text.count(old)==1, (name,text.count(old))
    text=text.replace(old,"new org.telegram.ui.Wallet.PearMoneyFragment()")
    p.write_text(text)
PY
git add TMessagesProj/src/main/java/org/telegram/ui/{DialogsActivity,SettingsActivity}.java
# Verify the actual schema, application identity, pinned server, and login branding.
grep -Eq 'public static final int LAYER = 237;' TMessagesProj/src/main/java/org/telegram/tgnet/TLRPC.java
grep -qx 'APP_PACKAGE=com.peargram.messenger' gradle.properties
grep -q '64\.188\.64\.77' TMessagesProj/src/main/java/org/telegram/owpengram/OwpengramServers.java
grep -Eq 'ID_OWPENGRAM[[:space:]]*=[[:space:]]*"peargram"' TMessagesProj/src/main/java/org/telegram/owpengram/OwpengramServers.java
grep -q 'pear-me.duckdns.org' TMessagesProj/src/main/java/org/telegram/owpengram/OwpengramServers.java
grep -q 'peargram_logo' TMessagesProj/src/main/java/org/telegram/ui/LoginActivity.java
grep -q 'Connecting to PearGram' TMessagesProj/src/main/java/org/telegram/ui/ServerSelectFragment.java
test -f TMessagesProj/src/main/res/drawable-nodpi/peargram_logo.png
git diff --check --cached "$UPSTREAM" -- TMessagesProj/src/main/java/org/telegram/messenger/LocaleController.java TMessagesProj/src/main/java/org/telegram/ui/Gifts/GiftSheet.java TMessagesProj/src/main/java/org/telegram/ui/IntroActivity.java TMessagesProj/src/main/java/org/telegram/ui/ServerSelectFragment.java
git submodule sync --recursive
git submodule update --init --recursive --jobs 4
grep -q 'R.drawable.peargram_login_mark' TMessagesProj/src/main/java/org/telegram/ui/IntroActivity.java
echo "Layer 237 source preparation passed" | tee -a "$report"
