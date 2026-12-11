# APP-25 — A Python app on a phone shows JPEG and PNG pictures, such as a camera's or an album cover, in an image node, decoded at the node's size

## need

A person joins an MJPEG camera from a Python app and sees its picture in the app's screen and in the live wallpaper. The
Android app has no JPEG decoder of its own: the phone's decoder makes the picture, at the size the image node's box needs
and not at the camera's full size, so a 1920x1080 frame shown in a 179x199 box costs a fraction of the time and memory.
Python never holds a frame: it feeds the bytes it reads and says which link the picture is for.

## accepts

- `android_picture_probe()` reads a JPEG's header with no decoder and accepts baseline, progressive, gray, 4:2:0, 4:2:2 and 4:4:4; CMYK, arithmetic, lossless, 12-bit, a non-JPEG, a cut header, over 4 MiB and no end marker each give their HW-185 status (`android/test/test_picture.py`)
- the 16-megapixel and 8 MiB caps, the reduction and the picture's size come from the platform decoder's own header parse, before it decodes, never from the probe: a header hiding a 16x16 frame in front of an 18-megapixel one is refused as over 16 megapixels with no decode (same test, Pillow's header parse standing in for BitmapFactory's)
- hypothesis: on a phone BitmapFactory's bounds pass (`inJustDecodeBounds`) reads the size its decode then makes; not run on the emulator
- the decoder reduces by the largest of 1, 2, 4 and 8 whose reduced size still covers the box, then resizes bilinearly by less than 2x to the box's fit; a picture is kept in proportion and never enlarged (same test)
- the pixels match an independent reference (Pillow's full decode, area-averaged to the size) within a stated tolerance at each reduction, for a progressive file, for restart markers and for odd sizes (same test; the platform decoder is a host stand-in: Pillow's DCT-scaled decode of the same bytes)
- a frame that is refused leaves the node's last picture, a node that is gone abandons the finished picture, and only the newest finished picture waits for the renderer (same test, fake nodes)
- EXIF orientation is ignored, as BitmapFactory ignores it
- a PNG is probed from its signature and header (its size, a cut file with no end chunk), held to the same caps on the decoder's size and decoded by the platform at the same reductions; its transparency is dropped (`android/test/test_picture.py`, Pillow standing in for the decoder)
- `lumilang.picture_feed(bytes)`, `lumilang.picture_show(link)`, `lumilang.picture_reset()` and `lumilang.picture_wanted(link)` exist for a Python app the APK carries with the network grant and for no other script; a refused frame raises ValueError naming the reason
- on the API 28 emulator BitmapFactory decodes the same set as the host stand-in within the same tolerance at each reduction (`android/test/emulator_picture.py`)
- hypothesis: a stream shows in the app's screen on the emulator: the camera app pulled and decoded 256 frames of each of four mock streams, but no picture of the node was captured (`android/test/emulator_camera.py`)
- hypothesis: the live wallpaper mirrors the app's screen and so shows the same pictures; its own window has not been looked at

## note

Only the Android app's build compiles `android_picture.c`; no chip image changes. Android's decoder lends more than the
ESP32-P4's codec takes (HW-185 keeps baseline only there), so the Android entry does not go through `image_decode_jpeg()`.
