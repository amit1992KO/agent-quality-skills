#!/bin/bash
# Copy the invented project into the empty workspace.
cp -R "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/project/." .
