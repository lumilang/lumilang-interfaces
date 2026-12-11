# APP-22 — The dev Android app updates itself from the APK its public channel publishes, on a tap

## need

Whoever develops on the dev Android app updates it without uninstalling it: the app tells them a newer build
exists and installs it when they tap, and a build that is not the one the site published is never installed.

## accepts

- a build made with APK_UPDATE_URL carries it as assets/update.txt and mkapk.py writes latest-shaped JSON beside the APK (versionCode, versionName, size, sha256, file)
- a build without APK_UPDATE_URL opens no connection for updates and shows no update control; the URL is in no committed file; no service runs for updates
- on start (a day apart at most) and on the Check for update row, a manifest whose versionCode is above the installed one shows one line with version and size and an install button
- the install button streams the APK into a PackageInstaller session over https, commits it only when its SHA-256 and size are the manifest's, and Android asks its own confirmation; nothing installs without a tap
- an update signed with the installed app's key replaces it and the app's preferences are still there; an APK signed with another key, or whose hash is not the manifest's, is not installed and the app says why
- an http:// base, a manifest that is not one flat object of the documented fields, or a file name with a path is no update
- a build with assets/apk_ota.txt (the dev APK) takes an APK sent over the broker as a retained manifest and 32,768-byte chunks, 4 at a time and not on a metered network, and keeps one verified copy in app-private storage
- a copy is offered only when its size, SHA-256 and signer are the manifest's and the app's own; a lost link resumes from the chunks held, and a copy not newer than the installed build is deleted
- the launcher's Updates page (APP-37) has a source setting, https (default) or the last OTA copy, two rows each with version, size and newer or older; the button installs the chosen row, and the last copy needs no network
- tools/androidota.py refuses an unsigned APK, one another key signed, one not newer than the phone's, or one without assets/update.txt naming an https:// folder (the installed app would look for no update again), and clears the retained copy once the phone holds it
- tools/androidota.py reads the signer with the JDK mkapk.py uses, and a signer it cannot read is refused with apksigner's own message
- a build of main also builds the channel's APK with no broker login (mkapk.py --public, signed with the stable key), and the pages job publishes it with a latest.json under the site's store folder, android/dev, on main alone
- an APK on the public site holds no assets/broker.txt and none of the build's passwords, and its update URL is the folder it is served from: the pages job refuses to publish otherwise
- an update from a build that carried the login to the public APK leaves the panel's broker login in the app's private files, which the app was given once per build
- the published latest.json, then the APK it names, are read back from the public URL with their size and SHA-256
- the dev APK is published by a job of its own whenever main's android job succeeded and the pages job did not, never from a failed android job, and the folder holds one APK, the newest; a scheduled run fails when the served versionCode is over two days behind main's HEAD commit time (android_channel.py fresh)
