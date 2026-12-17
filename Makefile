.PHONY: check package clean

check:
	python3 -m py_compile tools/check-syntax.py tools/build-app.py
	python3 tools/check-syntax.py

# Build the app-only ZIP for CouchPotatoGameMachine (web-static app)
package:
	@python3 tools/build-app.py

clean:
	rm -rf out dist __pycache__ tools/__pycache__
