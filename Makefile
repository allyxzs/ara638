.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara638 demo

grafico:
	./bin/ara638 grafico assets/grafico.svg

serve:
	./bin/ara638 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara638 grafico /tmp/grafico-638.svg
	diff assets/grafico.svg /tmp/grafico-638.svg
	./bin/ara638 buscar orçamento exemplo/reuniao.srt

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
