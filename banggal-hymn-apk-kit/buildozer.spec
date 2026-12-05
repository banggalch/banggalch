[app]

# (str) Title of your application
title = 방갈교회 찬송가

# (str) Package name
package.name = hymnsearch

# (str) Package domain (needed for android/ios packaging)
package.domain = org.banggal

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,ttf,otf,json

# (str) Application versioning (method 1)
version = 1.1.0

# (list) Application requirements
requirements = hostpython3==3.11.5,python3==3.11.5,kivy==2.3.0,pyjnius,android

# (str) Supported orientation (landscape, portrait or all)
orientation = all

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 0

# (int) Target Android API, should be as high as possible.
android.api = 33
android.build_tools = 34.0.0

# (int) Minimum API your APK / AAB will support.
android.minapi = 24

# (str) Android NDK version to use
android.ndk = 25b

# (bool) If True, then skip trying to update the Android sdk
android.accept_sdk_license = True

# (list) The Android archs to build for (Galaxy Tab supports arm64-v8a)
android.archs = arm64-v8a, armeabi-v7a

# (bool) enables Android auto backup feature (Android API >=23)
android.allow_backup = True

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 0
