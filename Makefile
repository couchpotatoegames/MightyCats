.PHONY: previews check serve clean

previews:
	node tools/capture.js
	python3 tools/svg2png.py

check:
	python3 tools/check-syntax.py

serve:
	python3 -m http.server 8000 --bind 0.0.0.0

clean:
	rm -rf out
