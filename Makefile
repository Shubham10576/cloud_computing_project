PYTHON ?= python

.PHONY: install etl db sql test check all dashboard docker-build docker-run

install:
	$(PYTHON) -m pip install -r requirements.txt

etl:
	$(PYTHON) manage.py etl

db:
	$(PYTHON) manage.py db

sql:
	$(PYTHON) manage.py sql

test:
	$(PYTHON) manage.py test

check:
	$(PYTHON) manage.py check

all:
	$(PYTHON) manage.py all

dashboard:
	$(PYTHON) manage.py dashboard

docker-build:
	docker build -t student-performance-dashboard .

docker-run:
	docker run --rm -p 8501:8501 student-performance-dashboard
