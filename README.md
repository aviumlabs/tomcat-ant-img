# An Apache Tomcat Java Build Container

This is an Apache Tomcat 9 OpenJDK 21 Docker image based on the Avium Labs 
tomcat:9.0.nnn-alpine image.

GitHub: https://github.com/aviumlabs/tomcat-img

This image includes Apache Ant and ant-contrib.

Current Apache Tomcat version: 9.0.123

## Build an Image

Remember to replace `aviumlabs` with your own namespace tag when building your own image.

### Build Default

```sh
export TC_VERSION=9.0.123
```

**Regular build**  
```sh
docker build --pull --no-cache -t aviumlabs/tomcat-ant:$TC_VERSION-alpine .
```

**Build with sbom and provenance** 
```sh
docker build --pull --no-cache -t aviumlabs/tomcat-ant:$TC_VERSION-alpine --provenance=mode=max --sbom=true .
```

```sh
export INST_NAME=tc1
```

```sh
docker run -h ap2.aviumlabs.test --name ap2 -p 8090:8090 -p 8443:8443 -v ap2_tc_backup:/opt/backup -v ap2_tc_inst_logs:/opt/tomcat/instances/$INST_NAME/logs -v ap2_tc_inst_conf:/opt/tomcat/instances/$INST_NAME/conf -v ap2_tc_secrets:/opt/secrets -v ap2_tc_inst_webapps:/opt/tomcat/instances/$INST_NAME/webapps -it --rm aviumlabs/tomcat-ant:$TC_VERSION-alpine
```


## Runtime

```sh
docker exec -it -w /opt/tomcat ap2 /bin/ash
```

```sh
java --version
```

>  
> openjdk 21.0.12 2026-07-21  
> OpenJDK Runtime Environment (build 21.0.12+8-alpine-r0)  
> OpenJDK 64-Bit Server VM (build 21.0.12+8-alpine-r0, mixed mode, sharing)
>  

```sh
psql --version
```

>  
> psql (PostgreSQL) 18.7  
>  


## Ant Home

/usr/share/java/apache-ant/

**Ant Libraby Path**

/usr/share/java/apache-ant/lib

## deptools.py

The image bundles the generic Tomcat/PostgreSQL deployment helper `deptools.py`
at `/usr/local/bin/deptools.py`. It provides reusable primitives that can be 
re-used in other projects:

- `run_command(cmd, description, cwd=None, fail_marker=None)` — runs a command, 
  streaming its output to the terminal and log. It fails if the command
  exits non-zero or, when `fail_marker` is set, if that marker appears in its
  output. Failures raise `CommandFailedError` so callers can surface them with a
  non-zero exit code.
- `get_postgresql_url(database)` — builds a PostgreSQL connection URL from
  environment variables. When `POSTGRES_PASSWORD_FILE` ends with `.pgpass` the
  password is intentionally omitted from the URL (read via `PGPASSFILE` instead).
- `get_tomcat_mgr_url()` — builds the Tomcat Manager text-interface URL. The host
  defaults to `socket.getfqdn()` but can be overridden with the `HOSTNAME_FQDN`
  environment variable so an instance can target a fully-qualified pod name.
  `HOSTNAME_FQDN` is the same variable the parent image's `entrypoint.sh` uses to
  name the Tomcat instance, so the Manager URL targets the same virtual host.
- `deploy_war`, `backup_db`, `create_database`, `install_db_schema`,
  `start_app`, `stop_app`, `reload_app`, `is_app_running`, `status_app`.
- `CommandFailedError` - raised (by `run_command`) when a command exits
  non-zero or when a `fail_marker` appears in its output. It carries the
  command's description and return code so failures surface with a non-zero
  exit code.

## Supplying HOSTNAME_FQDN

`HOSTNAME_FQDN` is provided at **runtime**, not baked into the image. Inject it
via `docker run` or a Kubernetes `env:` block:

```sh
docker run -e HOSTNAME_FQDN=ap2.aviumlabs.test --name ap2 -p 8090:8090 -p 8443:8443 \
    ... aviumlabs/tomcat-ant:$TC_VERSION-alpine
```

```yaml
env:
  - name: HOSTNAME_FQDN
    value: "ap2.aviumlabs.test"
```

It should be set to the Kubernetes **Service** FQDN (which is stable across
rollouts), not the pod name. If unset, the container's fully-qualified DNS name
(`socket.getfqdn()`) is used.

## Command-Line Interface

`deptools.py` also exposes these operations directly, mirroring the public
Python functions above. Run `deptools.py --help` for the full list:

These examples are based on the `docker run` above. If you change the container 
name, replace `ap2` in the below commands with your container name.

```sh
docker exec ap2 deptools.py --help
```

Backup a database schema:
```sh
docker exec ap2 deptools.py --backup-db <database>>
```

Deploy a WAR file (app context is derived from the archive name):
```sh
docker exec ap2 deptools.py --deploy-war /opt/backup/<project>/build/<project>.war
```


Start, reload, and stop a deployed web application:
```sh
docker exec ap2 deptools.py --start-app <project>
```

```sh
docker exec ap2 deptools.py --reload-app <project>
```

```sh
docker exec ap2 deptools.py --stop-app <project>
```

Check the status of a deployed web application:
```sh
docker exec ap2 deptools.py --status <project>
```

All command execution in `deptools.py` is routed through `run_command` for
consistent logging and error handling.

## Internal

Push to docker hub:
```sh
docker push aviumlabs/tomcat-ant:$TC_VERSION-alpine
```

