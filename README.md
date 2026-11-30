# An Apache Tomcat Java Build Container

This is an Apache Tomcat 9 OpenJDK 21 Docker image based on the Avium Labs 
tomcat:9.0.nnn-alpine image.

GitHub: https://github.com/aviumlabs/tomcat-ant-img

This image includes Apache Ant and ant-contrib.

Current Apache Tomcat version: 9.0.123


## Default Image Build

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

## Default Container Run

** Source the environment variables needed to start the container:**
```sh
set -a
```

```sh
. .env
```

```sh
set +a
```

**Start the container:**
```sh
docker run \
--name ${TC_NAME} \
--env-file .env \
-e TC_HOSTNAME_FQDN=${TC_HOSTNAME_FQDN} \
-p ${TC_NON_SECURE_PORT}:${TC_NON_SECURE_PORT} \
-p ${TC_SECURE_PORT}:${TC_SECURE_PORT} \
-v ${TC_NAME}_tc_secrets:/opt/secrets \
-v ${TC_NAME}_tc_backup:/opt/backup \
-v ${TC_NAME}_tc_inst_logs:/opt/tomcat/instances/${TC_INSTANCE_NAME}/logs \
-v ${TC_NAME}_tc_inst_conf:/opt/tomcat/instances/${TC_INSTANCE_NAME}/conf \
-v ${TC_NAME}_tc_inst_webapps:/opt/tomcat/instances/${TC_INSTANCE_NAME}/webapps \
-it --rm aviumlabs/tomcat-ant:${TC_VERSION}-alpine 
```

## Default Runtime Access

```sh
docker exec -it -w /opt/tomcat $TC_NAME /bin/ash
```

```sh
java --version
```

>  
> openjdk 21.0.13.1 2026-11-17  
> OpenJDK Runtime Environment (build 21.0.13.1+2-alpine-r0)  
> OpenJDK 64-Bit Server VM (build 21.0.13.1+2-alpine-r0, mixed mode, sharing)  
>  

```sh
psql --version
```

>  
> psql (PostgreSQL) 18.7  
> 

## Build Your Own Image

The image ships with default settings, but you can customize it for your
environment before building. Two files control the image:

- **`tomcat.conf`** — the Tomcat instance configuration: the Manager and Tomcat
  users (`rpauser`, `jmxuser`), their password files, and the keystore section.
- **`.env`** — the container environment: the HTTP/HTTPS ports, the instance
  name, and the virtual host name.

**1. Edit `tomcat.conf`**

Change the values to match your deployment. For example, to use a different
Manager user and password file:

```ini
[tomcat]
home = /opt/tomcat
configured = false
pwlength = 16
runtime_env = Production
manager = manager
rpauser = rpauser
jmxuser = jmxuser
managerpass = manager.pass
rpapass = rpauser.pass
jmxpass = jmxuser.pass


[keystore]
org = Avium Labs
locality = Washington
country = US
keystore = tomcat.jks
keystore_pass = keystore.pass
validity = 180
```

**2. Edit `.env`**

Set the ports, instance name, and virtual host. These values are loaded with
`docker run --env-file .env` and seed the container's environment:

```sh
TC_NAME=ap2
TC_NON_SECURE_PORT=8090
TC_SECURE_PORT=8443
TC_INSTANCE_NAME=tc1
TC_HOSTNAME_FQDN=ap2.aviumlabs.test
```

- `TC_NON_SECURE_PORT` / `TC_SECURE_PORT` must be greater than 1024 (the
  container runs as an unprivileged user).
- `INSTANCE_NAME` must match the instance name used in the volume mount paths.
- `HOSTNAME_FQDN` is used for the Tomcat `Host` element, the HTTPS certificate
  `keyAlias`, and the Manager virtual-host directory.

**3. Build**

```sh
export TC_VERSION=9.0.123
```

```sh
docker build --pull --no-cache -t <your_namespace>/tomcat-ant:${TC_VERSION}-alpine .
```

**4. Run**

Source the environment variables needed to start the container:
```sh
set -a
```

```sh
. .env
```

```sh
set +a
```

Start the container:
```sh
docker run \
--name ${TC_HOSTNAME} \
--env-file .env \
-e TC_HOSTNAME_FQDN=${TC_HOSTNAME_FQDN} \
-p ${TC_NON_SECURE_PORT}:${TC_NON_SECURE_PORT} \
-p ${TC_SECURE_PORT}:${TC_SECURE_PORT} \
-v ${TC_NAME}_tc_secrets:/opt/secrets \
-v ${TC_NAME}_tc_backup:/opt/backup \
-v ${TC_NAME}_tc_inst_logs:/opt/tomcat/instances/${TC_INSTANCE_NAME}/logs \
-v ${TC_NAME}_tc_inst_conf:/opt/tomcat/instances/${TC_INSTANCE_NAME}/conf \
-v ${TC_NAME}_tc_inst_webapps:/opt/tomcat/instances/${TC_INSTANCE_NAME}/webapps \
-it --rm aviumlabs/tomcat-ant:${TC_VERSION}-alpine
```

> **Note:** `server.xml` is only edited on the first start, so changing a port
> requires resetting `configured = false` in `tomcat.conf` and restarting the
> container.

**5. Runtime Access

```sh
docker exec -it -w /opt/tomcat <container_name> /bin/ash
```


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


## Configuration

Container configuration is provided at **runtime** via the committed `.env`
file, loaded with `docker run --env-file .env`. It sets the `TC_*` variables
that the parent `entrypoint.sh` and `deptools.py` read:

- `TC_NAME` — container name and docker volume prefix (e.g. `ap2_tc_*`)
- `TC_INSTANCE_NAME` — Tomcat instance name (jvmRoute and instance log prefix)
- `TC_HOSTNAME_FQDN` — virtual host (the Kubernetes **Service** FQDN for stable
  routing, not the pod name)
- `TC_NON_SECURE_PORT` / `TC_SECURE_PORT` — HTTP/HTTPS connector ports
- `TC_REMOTE_ADDR_ALLOW` — comma-separated RemoteAddrValve allow list

`TC_HOSTNAME_FQDN` should be set to the Kubernetes **Service** FQDN (which is
stable across rollouts), not the pod name. If unset, the container's
fully-qualified DNS name (`socket.getfqdn()`) is used.


## Command-Line Interface

`deptools.py` also exposes these operations directly, mirroring the public
Python functions above. Run `deptools.py --help` for the full list:

These examples are based on the default image `docker run`.  

```sh
docker exec $TC_NAME deptools.py --help
```

Backup a database schema:
```sh
docker exec $TC_NAME deptools.py --backup-db <database>>
```

Deploy a WAR file (app context is derived from the archive name):
```sh
docker exec $TC_NAME deptools.py --deploy-war /opt/backup/<project>/build/<project>.war
```


Start, reload, and stop a deployed web application:
```sh
docker exec $TC_NAME deptools.py --start-app <project>
```

```sh
docker exec $TC_NAME deptools.py --reload-app <project>
```

```sh
docker exec $TC_NAME deptools.py --stop-app <project>
```

Check the status of a deployed web application:
```sh
docker exec $TC_NAME deptools.py --status <project>
```

All command execution in `deptools.py` is routed through `run_command` for
consistent logging and error handling.

## Internal

Push to docker hub:
```sh
docker push aviumlabs/tomcat-ant:$TC_VERSION-alpine
```

