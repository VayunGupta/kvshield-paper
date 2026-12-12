LATEX = pdflatex
.PHONY: all clean
all: report.pdf figures/system-overview.pdf

report.pdf: main.tex appendix.tex evaluation-settings.tex calibration-results.tex security-results.tex security-details.tex references.bib $(wildcard figures/*.tex figures/*.pdf figures/*.png) IEEEtran.cls | build
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	cd build && BIBINPUTS=..: bibtex main
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
	cp build/main.pdf report.pdf

figures/system-overview.pdf: figures/system-overview.tex figures/system-overview-standalone.tex | build
	$(LATEX) -interaction=nonstopmode -halt-on-error -output-directory=build -jobname=system-overview figures/system-overview-standalone.tex
	cp build/system-overview.pdf figures/system-overview.pdf

build:
	mkdir -p build

clean:
	$(RM) build/main.aux build/main.bbl build/main.blg build/main.log build/main.out build/main.pdf
