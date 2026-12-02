#!/usr/bin/env python
# deptools.py
# Copyright 2024, 2025, 2026 Michael Konrad 
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import configparser
import getopt
import logging
import os
import re
import requests
import shutil
import socket
import subprocess
import sys
import time

from pathlib import Path


class CommandFailedError(Exception):
    """Raised when a command fails: a non-zero exit code or the fail_marker
    string appears in the command's combined stdout/stderr output.

    Records the failing command's description and return code so callers can
    build a precise error message and distinguish a content-detected failure
    from a non-zero exit."""
    def __init__(self, description, return_code=None, fail_marker=None):
        self.description = description
        self.return_code = return_code
        self.fail_marker = fail_marker
        if return_code is not None:
            super().__init__(f"{description} failed with exit code {return_code}")
        else:
            super().__init__(f"{description} failed")


def main(argv):
    # main program
    help_text = """deptools.py [-h|--help] [-b|--backup-db DATABASE] 
                               [-d|--deploy-war FILE] [-s|--start-app APP]
                               [-r|--reload-app APP] [-t|--stop-app APP]
                               [-S|--status APP]
    Options:
    -h, --help                Show this help message and exit
    -b, --backup-db DATABASE  Backup the specified database schema
    -S, --status APP          Show the status of a deployed web application, provide
                              the name of the web application to check.
    -d, --deploy-war FILE     Deploy a web application archive, specify the full path 
                              of the web archive file. The application context is 
                              automatically determined from the wab archive file name.
    -s, --start-app APP       Start a deployed web application, provide the name of the 
                              web application to start.
    -r, --reload-app APP      Reload a deployed web application, provide the name of the 
                              web application to reload.
    -t, --stop-app APP        Stop a deployed web application, provide the name of the 
                              web application to stop.
    """

    try:
        opts, args = getopt.getopt(argv, "hb:d:s:r:t:S:", ["help", "backup-db=", "deploy-war=", 
                                                     "start-app=", "reload-app=", "stop-app=",
                                                     "status="])

        for opt, arg in opts:
            if opt in ('-h', '--help'):
                print(help_text)
                sys.exit()
            elif opt in ('-b', '--backup-db'):
                backup_db(arg)
                sys.exit()
            elif opt in ('-d', '--deploy-war'):
                deploy_war(arg)
                sys.exit()
            elif opt in ('-s', '--start-app'):
                start_app(arg)
                sys.exit()
            elif opt in ('-r', '--reload-app'):
                reload_app(arg)
                sys.exit()
            elif opt in ('-t', '--stop-app'):
                stop_app(arg)
                sys.exit()
            elif opt in ('-S', '--status'):
                status_app(arg)
                sys.exit()
            else:
                print(help_text)
                sys.exit()

    except getopt.GetoptError:
        print(help_text)
        sys.exit(2)


def deploy_war(war_file_path: str):
    logger = get_logger()
    logger.info("Preparing deployment...")
    print("Preparing deployment...")

    if war_file_path and os.path.exists(war_file_path):
        war_name = os.path.basename(war_file_path)
        app_context = os.path.splitext(war_name)[0]
            
        tomcat_url = get_tomcat_mgr_url()
        tomcat_user, tomcat_pass = get_tomcat_rpa_credentials()
        deploy_url = f"{tomcat_url}deploy?path=/{app_context}&update=true"
        with open(war_file_path, 'rb') as war_file:
            response = requests.put(deploy_url, auth=(tomcat_user, tomcat_pass), data=war_file, verify=False)
        if response.status_code == 200:
            logger.info(f"{app_context} deployed successfully.")
            print(f"{app_context} deployed successfully.")
        else:
            logger.error(f"Failed to deploy {app_context}. HTTP status code: {response.status_code}")
            print(f"Failed to deploy {app_context}. HTTP status code: {response.status_code}")
            sys.exit(1)
    else:
        logger.error(f"Web application archive {war_file_path} not found.")
        print(f"Web application archive {war_file_path} not found.")


def is_app_running(app: str) -> bool:
    logger = get_logger()
    # curl -u -k username:password https://localhost:8443/manager/text/list
    if app:
        if check_valid_characters(app):
            tomcat_url = get_tomcat_mgr_url()
            tomcat_user, tomcat_pass = get_tomcat_rpa_credentials()
            start_url = f"{tomcat_url}list"
            response = requests.get(start_url, auth=(tomcat_user, tomcat_pass), data=app, verify=False)
            if 200 == response.status_code:
                results = response.text.splitlines()
                match_term = f"/{app}:running"
                app_status = False
                for line in results:
                    if re.match(match_term, line):
                        app_status = True
                        break
            else:
                app_status = False
            return app_status
        else:
            logger.error("Invalid application name provided.")
            print("Invalid application name provided.")
            return False
    else:
        logger.error("Application name is required.")
        print("Application name is required.")
        return False


def status_app(app: str) -> bool:
    """Report whether a deployed web application is currently running.

    Validates the application name, then delegates to is_app_running() which
    queries the Tomcat Manager list endpoint. Prints and logs a clear status
    message and returns the boolean result.
    """
    logger = get_logger()
    if app:
        if check_valid_characters(app):
            logger.info(f"Checking status of application {app}...")
            print(f"Checking status of application {app}...")
            is_running = is_app_running(app)
            if is_running:
                logger.info(f"Application {app} is running.")
                print(f"Application {app} is running.")
                return True
            else:
                logger.info(f"Application {app} is not running.")
                print(f"Application {app} is not running.")
                return False
        else:
            logger.error("Application name provided is invalid.")
            print("Application name provided is invalid.")
    else:
        logger.error("Application name is required.")
        print("Application name is required.")
    return False



def reload_app(app: str):
    if app:
        logger = get_logger()
        if check_valid_characters(app):
            logger.info(f"Reloading application {app}...")
            print(f"Reloading application {app}...")
            tomcat_url = get_tomcat_mgr_url()
            tomcat_user, tomcat_pass = get_tomcat_rpa_credentials()
            start_url = f"{tomcat_url}reload?path=/{app}"
            response = requests.get(start_url, auth=(tomcat_user, tomcat_pass), verify=False)
            if 200 == response.status_code:
                logger.info(f"Reload response..{response.text}")
                print(f"Reload response..{response.text}")
            else:
                logger.error(f"Failed to reload {app}. HTTP status code..{response.status_code}.")
                print(f"Failed to reload {app}. HTTP status code..{response.status_code}.")
                logger.error(f"Reload response..{response.text}")
                print(f"Reload response..{response.text}.")


def start_app(app: str):
    logger = get_logger()
    if app:
        if check_valid_characters(app):
            logger.info(f"Starting application {app}...")
            print(f"Staring application {app}...")

            tomcat_url = get_tomcat_mgr_url()
            tomcat_user, tomcat_pass = get_tomcat_rpa_credentials()
            start_url = f"{tomcat_url}start?path=/{app}"
            response = requests.get(start_url, auth=(tomcat_user, tomcat_pass), verify=False)
            if 200 == response.status_code:
                logger.info(f"Start response..{response.text}.")
                print(f"Start response..{response.text}.")
                logger.info(f"{app} started successfully.")
                print(f"{app} started successfully.")
            else:
                logger.error(f"Failed to start {app}. HTTP status code..{response.status_code}")
                logger.error(f"Start response...{response.text}.")
                print(f"Failed to start {app}. HTTP status code..{response.status_code}")
                print(f"Start response..{response.text}.")
                sys.exit(1)
        else:
            logger.error("Application name provided is invalid.")
            print("Application name provided is invalid.")


def stop_app(app: str):
    if app:
        logger = get_logger()
        if check_valid_characters(app):
            logger.info(f"Stopping application {app}...")
            print(f"Stopping application {app}...")

            tomcat_url = get_tomcat_mgr_url()
            tomcat_user, tomcat_pass = get_tomcat_rpa_credentials()
            start_url = f"{tomcat_url}stop?path=/{app}"
            response = requests.get(start_url, auth=(tomcat_user, tomcat_pass), verify=False)
            if 200 == response.status_code:
                logger.info(f"Stop response...{response.text}.")
                print(f"Stop response...{response.text}.")
                logger.info(f"{app} stopped successfully.")
                print(f"{app} stopped successfully.")
            else:
                logger.error(f"Failed to stop {app}. HTTP status code..{response.status_code}")
                logger.error(f"Stop response...{response.text}.")
                print(f"Failed to stop {app}. HTTP status code..{response.status_code}")
                print(f"Stop response...{response.text}.")
                sys.exit(1)
        else:
            logger.error("Application name provided is invalid.")
            print("Application name provided is invalid.")


def backup_db(database: str):
    backup_path = os.environ['BACKUP_HOME']

    if database:
        logger = get_logger()
        if check_valid_characters(database):
            logger.info("Backup database...")
            pg_url = get_postgresql_url(database)

            run_command(['pg_dump', pg_url, '-F', 'c',
                         '-f', os.path.join(backup_path, f'{database}_backup.dump')],
                        "database backup")
        else:
            logger.error("Provided database is invalid.")
            print(("Provided database is invalid."))


def create_database(database: str):
    logger = get_logger()
    if database:
        if check_valid_characters(database):
            pg_url = get_postgresql_url(database)

            # Create the parent database if it does not exist
            create_database_sql = f'"CREATE DATABASE {database};"'

            run_command(['psql', pg_url, '-c', create_database_sql],
                        "database creation")
        else:
            logger.error("Provided database is invalid.")
            print("Provided database is invalid.")
    else:
        logger.error("Please specify the database to create.")
        print("Please specify the database to create.")


def install_db_schema(sql_file: str, database: str = 'postgres'):
    logger = get_logger()
    pg_url = get_postgresql_url(database)
    
    if os.path.exists(sql_file):
        load_sql_file(pg_url, sql_file)
    else:
        logger.error(f"Schema file not found...{sql_file}")
        print(f"Schema file not found... {sql_file}")
        raise FileNotFoundError(f"SQL file not found.")


def load_sql_file(pg_url, sql_file_path):
    logger = get_logger()
    # Load the SQL file into the PostgreSQL database using psql
    psql_command = [
        'psql',
        pg_url,
        '-f',
        sql_file_path
    ]

    run_command(['psql', pg_url, '-f', sql_file_path], "SQL file load")


def check_valid_characters(value: str):
    if not re.match("^[a-z]*$", value):
        return False
    # Only alpha characters allowed
    return True


def get_logger():
    if 'BACKUP_HOME' not in os.environ:
        default_backup_home = "/opt/backup"
        if os.path.exists(default_backup_home):
            os.environ['BACKUP_HOME'] = default_backup_home
        else:
            raise EnvironmentError("BACKUP_HOME environment variable is not set.")
    
    bk_path = os.environ['BACKUP_HOME']
    log_file = os.path.join(bk_path, 'deptools.log')

    logging.basicConfig(format='%(asctime)s %(message)s', filename=log_file, encoding='utf-8', level=logging.INFO)
    logger = logging.getLogger(__name__)

    return logger


def get_postgresql_url(database: str = 'postgres') -> str:
    """Build a PostgreSQL connection URL from environment variables.

    The password is read from POSTGRES_PASSWORD_FILE. When that file is named
    ``*.pgpass`` the password is intentionally left out of the URL so the psql
    client can read it via PGPASSFILE instead.
    """
    pg_host = os.environ.get('PG_HOST', 'localhost')
    pg_port = os.environ.get('PG_PORT', '5432')
    pg_user = os.environ.get('PG_USER', 'postgres')

    pg_pass_path = os.environ['POSTGRES_PASSWORD_FILE']
    if not os.path.exists(pg_pass_path):
        raise FileNotFoundError("PostgreSQL password file not found.")

    with open(pg_pass_path, 'r') as f:
        pg_pass = f.read().strip()

    if pg_pass and not pg_pass_path.endswith('.pgpass'):
        pg_url = f'postgresql://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{database}'
    else:
        pg_url = f'postgresql://{pg_user}@{pg_host}:{pg_port}/{database}'

    return pg_url


def get_tomcat_mgr_url() -> str:
    """Build the Tomcat Manager text-interface URL.

    The host is taken from TC_HOSTNAME_FQDN -- the same variable entrypoint.sh
    uses to name the instance -- so the Manager URL targets the same virtual
    host the keystore, Host element, and Manager directory were configured
    with. It defaults to socket.getfqdn() when unset, matching entrypoint.sh.
    """
    tls_port = os.environ.get('TC_SECURE_PORT', '8443') or '8443'
    tomcat_host = os.environ.get('TC_HOSTNAME_FQDN', socket.getfqdn())
    # Tomcat Manager text interface
    return f'https://{tomcat_host}:{tls_port}/manager/text/'


def get_tomcat_rpa_credentials():
    """Get the Tomcat Manager credentials from the local file store.

    Durning the container startup, the process checks if Tomcat has been  
    configured, if not it generates the secrets for managing Tomcat. By 
    default these are stored in the volume mounted to /opt/secret.
    """
    tomcat_config, keystore_config = parse_config()
    rpa_user = tomcat_config['rpauser']
    rpa_pass_file = tomcat_config['rpapass']
    rpauser_pass_path = os.path.join(os.environ['SECRETS_HOME'], rpa_pass_file)
    if os.path.exists(rpauser_pass_path):
        with open(rpauser_pass_path, 'r') as f:
            rpauser_pass = f.read().strip()
        if rpauser_pass and rpa_user:
            return rpa_user, rpauser_pass
        else:
            raise ValueError("RPA user password file is empty.")
    else:
        raise FileNotFoundError("RPA user password file not found.")


def normalize_line_endings(dest):
    with open(dest, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    with open(dest, 'w', encoding='utf-8') as f:
        for line in lines:
            f.write(line.replace('\r', ''))


def run_command(cmd, description, cwd=None, fail_marker=None):
    """Run an external command, streaming its output to the terminal and log.

    The command is considered failed if it exits non-zero or, when ``fail_marker``
    is provided, if that marker string appears in its output. On failure a
    CommandFailedError is raised after printing and logging an error message.
    """
    logger = get_logger()
    logger.info(f"Running {description}...")
    print(f"Running {description}...")

    build_failed_by_content = False

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,  # Line buffered
            cwd=cwd
        )

        if process.stdout:
            for line in process.stdout:
                clean_line = line.rstrip()
                if clean_line:
                    print(clean_line)
                    logger.info(clean_line)
                    if fail_marker and fail_marker in clean_line:
                        build_failed_by_content = True

        process.wait()
        return_code = process.returncode

        if return_code != 0 or build_failed_by_content:
            error_msg = f"{description} failed"
            if build_failed_by_content and return_code == 0:
                error_msg += f" (detected via '{fail_marker}' in output)"
            else:
                error_msg += f" with exit code {return_code}"

            logger.error(error_msg)
            print(error_msg)
            raise CommandFailedError(description, return_code, fail_marker)

        return return_code

    except Exception as e:
        if isinstance(e, CommandFailedError):
            raise e
        error_msg = f"Exception during {description}: {str(e)}"
        logger.error(error_msg)
        print(error_msg)
        raise CommandFailedError(error_msg)


def safe_copy(src, dest, is_dir=True):
    logger = get_logger()
    """
    Helper to copy files or directories with error handling and logging.
    """
    try:
        if is_dir:
            shutil.copytree(src, dest, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dest)
        logger.info(f"Successfully copied {src} to {dest}")
    except Exception as e:
        error_msg = f"Failed to copy {src} to {dest}: {str(e)}"
        logger.error(error_msg)
        print(error_msg)
        raise CommandFailedError(error_msg)


def parse_config():
    logger = get_logger()
    conf_file = os.path.join(os.environ['WORKDIR'], '.tomcat.conf')
    parser = configparser.ConfigParser()
    parser.read(conf_file)
    # Tomcat configuration dictionary
    tomcat_config = {}
    if 'tomcat' in parser:
        tomcat_config = dict(parser['tomcat'])
    # Keystore configuration dictionary
    keystore_config = {}
    if 'keystore' in parser:
        keystore_config = dict(parser['keystore'])
    # return configuration dictionaries
    return tomcat_config, keystore_config


if __name__ == '__main__':
    main(sys.argv[1:])
