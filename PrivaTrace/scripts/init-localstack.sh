#!/bin/bash
awslocal s3 mb s3://jhalak-629382882158-us-east-1 || true
echo "Initialization complete. Using existing folders."
