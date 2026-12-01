# A throwaway box for running the agent. The agent's run_command tool can do anything
# your user can do, so do not run it straight on a machine you care about.
#   docker build -t coding-agent .
#   docker run --rm -it --network none -v "$PWD/model.gguf:/lab/model.gguf:ro" coding-agent
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir llama-cpp-python
WORKDIR /lab
COPY agent.py agent_v1.py stages.py ./
COPY shop ./shop
RUN useradd -m lab && chown -R lab /lab
USER lab
CMD ["python", "agent.py"]
