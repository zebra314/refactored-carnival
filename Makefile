SEARCH_SCRIPT = $(PWD)/./search_paper.sh

.PHONY: install-cron show-cron uninstall-cron

all:

test:
	./$(SEARCH_SCRIPT)

show-cron:
	@crontab -l

install-cron: prepare-log
	@(crontab -l 2>/dev/null | grep -v -F "$(SEARCH_SCRIPT)"; \
	  echo "0 7,12,18 * * * $(SEARCH_SCRIPT)") | crontab -

uninstall-cron:
	@(crontab -l 2>/dev/null | \
	  grep -v -F "$(SEARCH_SCRIPT)") | crontab -