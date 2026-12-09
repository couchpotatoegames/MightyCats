.PHONY: previews check serve clean package

previews:
	node tools/capture.js
	python3 tools/svg2png.py

check:
	python3 tools/check-syntax.py
	python3 -m py_compile serve_dual.py
	bash -n deploy/build-mightycats-image.sh

serve:
	python3 -m http.server 8000 --bind 0.0.0.0

# Build the update package to upload as a GitHub Release asset.
# Upload the resulting file as: mightycats-app.zip
package:
	@mkdir -p dist
	@python3 -c "import zipfile,os,hashlib; \
out='dist/mightycats-app.zip'; \
files=['index.html','serve_dual.py','anleitung.html','qr.html','wifi.html','VERSION','UPDATE_URL.txt','qr-ap-url.png','qr-ap-url.svg','qr-lan-url.png','qr-lan-url.svg','qr-wifi.png','qr-wifi.svg','wifi-qr.png']; \
allf=[f for f in files if os.path.exists(f)]; \
allf+= [os.path.join(r,fn) for d in ['sounds','docs'] if os.path.isdir(d) for r,ds,fs in os.walk(d) for fn in sorted(fs) if '__pycache__' not in r]; \
allf=sorted(set(allf)); \
sums=''.join(hashlib.sha256(open(f,'rb').read()).hexdigest()+'  '+f+'\\n' for f in allf); \
z=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9); \
[ z.write(f,f) for f in allf ]; z.writestr('SHA256SUMS',sums); z.close(); \
print('Created',out,'('+str(os.path.getsize(out))+' bytes,',len(allf)+1,'entries) version',open('VERSION').read().strip())"

clean:
	rm -rf out dist
