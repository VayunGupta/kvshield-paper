LATEX = pdflatex
.PHONY: all clean
all: report.pdf

report.pdf: main.tex appendix.tex references.bib figures/paired-cost.pdf IEEEtran.cls | build
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	cd build && BIBINPUTS=..: bibtex main
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	cp build/main.pdf report.pdf

build:
	mkdir -p build

clean:
	$(RM) build/main.aux build/main.bbl build/main.blg build/main.log build/main.out build/main.pdf
