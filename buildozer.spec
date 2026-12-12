[app]
title = Tea Cashbox
package.name = teacashbox
package.domain = org.teashop
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,db,json
version = 1.0.0
requirements = python3,kivy==2.3.1,kivymd==1.2.0,materialyoucolor,asynckivy,sqlite3
orientation = all
fullscreen = 0
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 26
android.ndk = 25b
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True

[buildozer]
log_level = 1
warn_on_root = 1
