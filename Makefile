#
# Automatic Dependent Surveillance - Broadcast
#
#
adsb-rtl:
	/app/build/dump1090-master2/dump1090 --interactive
display:
	/app/build/dump1090-master2/dump1090 \
		--interactive \
		--net --net-only \
		--net-bind-address scratch.local \
		--net-bi-port 30005
waterfall:
	gqrx
display2:
	watch -n1 ' jq -r " .aircraft[] | select(.seen < 5) | [ (.flight // \"---\"), .hex, (.alt_baro // \"ground\"), (.gs // 0), (.track // 0), (.lat // 0), (.lon // 0) ] | @tsv " /run/readsb/aircraft.json | column -t '

