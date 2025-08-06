#!/bin/bash

echo "Starting Ollama server..."
ollama serve &

echo "Waiting for Ollama server to be active..."
until ollama list | grep -q 'NAME'; do
  sleep 1
done

echo "Running model..."
ollama run gemma3:1b

# Wait to keep the container alive
wait
