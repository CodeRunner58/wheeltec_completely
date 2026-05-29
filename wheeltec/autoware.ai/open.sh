#! /bin/bash

### BEGIN INIT

bash -c "cd /home/wheeltec/autoware.ai/docker/generic/;sudo ./run.sh -c on"
sleep 5

wait
exit 0

