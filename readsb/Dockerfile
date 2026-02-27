FROM mikenye/readsb:latest

ENTRYPOINT ["readsb"]
# CMD ["--device-type=rtlsdr","--net","--quiet"]
CMD ["--net --net-only", "--net-connector", "host.docker.internal,30005,beast_out"]
# CMD ["--net-only", "--net-connector", "localhost,30005,beast_out"]
