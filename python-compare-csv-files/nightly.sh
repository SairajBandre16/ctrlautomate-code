#!/bin/sh
cd /home/me/exports || exit 2
python3 csv_compare.py yesterday.csv today.csv --key sku --strip --numbers --out changes.csv
case $? in
  0) echo "no changes" ;;
  1) echo "changes found: see changes.csv" ;;
  *) echo "compare FAILED" >&2; exit 2 ;;
esac
