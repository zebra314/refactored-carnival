SEARCH_SCRIPT = $(CURDIR)/search_paper.sh

.PHONY: install-cron show-cron uninstall-cron

all: uninstall-cron install-cron show-cron

test:
	$(SEARCH_SCRIPT)

show-cron:
	@crontab -l

install-cron:
	@(crontab -l 2>/dev/null | grep -v -F "$(SEARCH_SCRIPT)"; \
	  echo "0 * * * * $(SEARCH_SCRIPT)") | crontab -
	@echo "Cron installed (runs hourly)."

uninstall-cron:
	@(crontab -l 2>/dev/null | \
	  grep -v -F "$(SEARCH_SCRIPT)") | crontab -
	@echo "Cron uninstalled."
