FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/21Bhang/Dayom_Lab1"
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2
COPY requirements-gpt.txt .
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu -r requirements-gpt.txt \
    && useradd --uid 10001 --create-home pilot \
    && mkdir -p runs/v4 runs/v5 runs/pilot runs/studio \
    && chown -R pilot:pilot runs
COPY studio_*.py pilot_*.py chat_sft.py gpt_io.py model.py nuer_bpe.py sft_format.py ./
COPY studio/ studio/
COPY pilot/tasks.json pilot/
COPY data/nus/tokenizer.json data/nus/
USER pilot
EXPOSE 8765
CMD ["python", "studio_server.py", "--container"]
