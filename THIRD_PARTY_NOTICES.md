# Giấy phép bên thứ ba

Kho này **không chứa** mã hay model của bên thứ ba: bộ cài (`install.ps1` / `install.sh`) tải chúng về máy người dùng
từ nguồn chính thức. Mỗi thành phần giữ giấy phép riêng dưới đây; khi dùng hoặc phân phối lại, hãy tuân theo giấy phép
gốc của từng thành phần.

## Thư viện và công cụ

| Thành phần | Dùng để | Giấy phép | Nguồn |
|---|---|---|---|
| video-shotcraft | Thư viện thẻ animation; demo của thẻ được chép vào dự án Remotion của từng job | Apache-2.0 | https://github.com/Vincentwei1021/video-shotcraft |
| Remotion (`remotion`, `@remotion/cli`, `@remotion/google-fonts`, `@remotion/motion-blur`) | Dựng và render video | Remotion License — miễn phí cho cá nhân, tổ chức phi lợi nhuận và công ty tối đa 3 người; công ty lớn hơn cần giấy phép công ty | https://www.remotion.dev/license |
| React, React DOM | Giao diện cảnh trong Remotion | MIT | https://github.com/facebook/react |
| Playwright | Quay màn hình trang web | Apache-2.0 | https://github.com/microsoft/playwright |
| TypeScript | Kiểm kiểu dự án Remotion | Apache-2.0 | https://github.com/microsoft/TypeScript |
| VieNeu-TTS (`vieneu`) | Đọc giọng tiếng Việt | Apache-2.0 | https://github.com/pnnbao97/VieNeu-TTS |
| faster-whisper | Chép lời | MIT | https://github.com/SYSTRAN/faster-whisper |
| CTranslate2 | Chạy model chép lời | MIT | https://github.com/OpenNMT/CTranslate2 |
| imageio-ffmpeg | Cung cấp ffmpeg | BSD-2-Clause | https://github.com/imageio/imageio-ffmpeg |
| FFmpeg (bản dựng đi kèm imageio-ffmpeg) | Xử lý âm thanh, video | LGPL-2.1+ / GPL-2.0+ tuỳ bản dựng | https://ffmpeg.org/legal.html |
| jsonschema | Kiểm định dạng file job | MIT | https://github.com/python-jsonschema/jsonschema |
| NumPy | Tính toán âm thanh | BSD-3-Clause (kèm 0BSD, MIT, Zlib, CC0-1.0 cho phần nhỏ) | https://github.com/numpy/numpy |
| python-soundfile | Đọc/ghi WAV | BSD-3-Clause | https://github.com/bastibe/python-soundfile |
| pyloudnorm | Chuẩn hoá âm lượng (LUFS) | MIT | https://github.com/csteinmetz1/pyloudnorm |
| pytest | Kiểm thử | MIT | https://github.com/pytest-dev/pytest |
| uv | Cài Python | MIT hoặc Apache-2.0 | https://github.com/astral-sh/uv |

## Model

| Model | Dùng để | Giấy phép | Nguồn |
|---|---|---|---|
| VieNeu-TTS v3 Turbo | Giọng đọc tiếng Việt | Apache-2.0 | https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo |
| MOSS Audio Tokenizer Nano (ONNX) | Bộ mã hoá âm thanh của VieNeu-TTS | Apache-2.0 | https://huggingface.co/OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX |
| faster-whisper large-v3-turbo | Chép lời | MIT | https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo |

## Font

| Font | Dùng để | Giấy phép | Nguồn |
|---|---|---|---|
| Be Vietnam Pro | Chữ chính, phụ đề | SIL Open Font License 1.1 | https://fonts.google.com/specimen/Be+Vietnam+Pro |
| JetBrains Mono | Chữ mono (có dấu tiếng Việt) | SIL Open Font License 1.1 | https://fonts.google.com/specimen/JetBrains+Mono |

Font được tải qua `@remotion/google-fonts` khi render.

## Nội dung video

Video tạo ra từ một video gốc vẫn mang nội dung (ý, lập luận, thông tin) của tác giả video gốc. Chỉ dựng lại video bạn
có quyền sử dụng, và ghi nguồn khi đăng lại.
