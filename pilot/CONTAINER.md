# Run the pilot container

Use Docker on the trusted station. From the extracted private kit or a
checkout containing the two private checkpoints, run in Bash or PowerShell.
Sign in to GHCR first if your package visibility requires it.

    docker run --rm --name dayom-pilot -p 127.0.0.1:8765:8765 --mount "type=bind,src=${PWD}/runs/v4,dst=/app/runs/v4,readonly" --mount "type=bind,src=${PWD}/runs/v5,dst=/app/runs/v5,readonly" -v dayom-reviews:/app/runs/pilot ghcr.io/21bhang/dayom_lab1:pilot-v1.0.0-rc.1

Open http://127.0.0.1:8765/pilot on this machine. Never publish the port
on all interfaces. Both folders must contain best.pt readable by UID 10001.
Keep only the required checkpoint in each mounted folder. The named volume
persists pilot reviews between sessions. Ordinary studio reviews outside
the pilot are ephemeral in this configuration.

From a second terminal while the container runs, inspect the aggregate.

    docker exec dayom-pilot python pilot_admin.py report

To withdraw a code, close the browser and stop the server first. Use the
same named volume and replace P03 with the requested code.

    docker run --rm -v dayom-reviews:/app/runs/pilot ghcr.io/21bhang/dayom_lab1:pilot-v1.0.0-rc.1 python pilot_admin.py withdraw P03 --confirm DELETE

For a local build use the same image name.

    docker build -t ghcr.io/21bhang/dayom_lab1:pilot-v1.0.0-rc.1 .

## Check the local checkpoint mounts

From the directory used for the Docker command, run the following before starting a visit. This checks file presence only. Let the application verify the weights during startup.

    python -c "from pathlib import Path; print({v: Path('runs', v, 'best.pt').is_file() for v in ('v4', 'v5')})"
