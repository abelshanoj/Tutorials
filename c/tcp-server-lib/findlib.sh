#!/bin/bash

p=$(ldd /bin/ls | grep 'libc.so' | awk '{print $3}')

echo $(dirname $p)