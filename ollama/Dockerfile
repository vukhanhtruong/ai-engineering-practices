FROM ollama/ollama:0.9.6

COPY ./run_ollama.sh /tmp/run_ollama.sh

WORKDIR /tmp

RUN chmod +x run_ollama.sh

EXPOSE 11434

ENTRYPOINT ["/tmp/run_ollama.sh"]

