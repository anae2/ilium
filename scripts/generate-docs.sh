#!/usr/bin/env bash
# generate-docs.sh – builds the MkDocs site for Ilium

# Ensure mkdocs is installed (available in the Helos environment)
if ! command -v mkdocs &>/dev/null; then
  echo "mkdocs not found – installing via pip"
  pip install mkdocs mkdocs-material > /dev/null
fi

# Build the site using the config file in the repository root
mkdocs build -f C:/Ilium/mkdocs.yml -d C:/Ilium/site

echo "Documentation site generated at C:/Ilium/site"
