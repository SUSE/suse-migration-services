# Copyright (c) 2018 SUSE Linux LLC.  All rights reserved.
#
# This file is part of suse-migration-services.
#
# suse-migration-services is free software: you can redistribute it and/or
# modify it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# suse-migration-services is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with suse-migration-services. If not, see <http://www.gnu.org/licenses/>
#
import logging
import os
import re
import time

# project
from suse_migration_services.command import Command
from suse_migration_services.migration_config import MigrationConfig
from suse_migration_services.defaults import Defaults
from suse_migration_services.logger import Logger
from suse_migration_services.zypper import Zypper

from suse_migration_services.exceptions import (
    DistMigrationZypperException,
)

# Seconds between two repository refresh attempts
REFRESH_POLL_INTERVAL = 5


class MigrateSystem:
    def __init__(self):
        """
        DistMigration run zypper based migration

        Call zypper migration plugin and migrate the system.
        The output of the call is logged on the system to migrate
        """
        Logger.setup()
        self.log = logging.getLogger(Defaults.get_migration_log_name())
        self.root_path = Defaults.get_system_root_path()
        self.exit_code_file = Defaults.get_migration_exit_code_file()

    def perform(self):
        try:
            self.log.info('Running migrate service')
            migration_config = MigrationConfig()
            migration_config.update_migration_config_file()
            self.log.info(
                'Config file content:\n{content}\n'.format(
                    content=migration_config.get_migration_config_file_content()
                )
            )
            if migration_config.get_preserve_info():
                # set potential missing settings in env
                self.log.info('Update env variables')
                Defaults.update_env(migration_config.get_preserve_info())
                Defaults.log_env(self.log)
            verbose_migration = '--no-verbose'
            if migration_config.is_verbosity_requested():
                verbose_migration = '--verbose'
            solver_case = Defaults.get_zypp_gen_solver_test_case()
            if migration_config.is_zypp_solver_test_case_requested():
                solver_case = '--debug-solver'
            os.environ['ZYPP_SINGLE_RPMTRANS'] = self.is_single_rpmtrans_requested()
            os.environ['ZYPP_NO_USRMERGE_PROTECT'] = self.is_single_rpmtrans_requested()

            # wait for the repositories before either migration path starts
            self.wait_for_repos_refresh(migration_config.get_repos_refresh_wait())

            if migration_config.is_zypper_migration_plugin_requested():
                zypper_call = Zypper.run(
                    [
                        'migration',
                        verbose_migration,
                        solver_case,
                        '--non-interactive',
                        '--gpg-auto-import-keys',
                        '--no-selfupdate',
                        '--auto-agree-with-licenses',
                        '--allow-vendor-change',
                        '--download',
                        'in-advance',
                        '--strict-errors-dist-migration',
                        '--replacefiles',
                        '--product',
                        migration_config.get_migration_product(),
                        '--root',
                        self.root_path,
                    ]
                    + migration_config.get_zypper_migrate_args()
                )
                if 'No migration available' in zypper_call.output:
                    raise DistMigrationZypperException(
                        'The package management system did not receive any upgrade target information from the repository server'
                    )
            else:
                zypper_call = Zypper.run(
                    Zypper.global_args()
                    + [
                        '--root',
                        self.root_path,
                        'dup',
                        '--auto-agree-with-licenses',
                        '--allow-vendor-change',
                        '--download',
                        'in-advance',
                        '--replacefiles',
                        '--allow-downgrade',
                    ]
                    + migration_config.get_zypper_migrate_args(),
                    raise_on_error=False,
                )
                zypper_call.raise_if_failed()
            # report success(0) return code
            with open(self.exit_code_file, 'w') as exit_code:
                exit_code.write('0{}'.format(os.linesep))
        except Exception as issue:
            etc_issue_path = os.sep.join([self.root_path, 'etc/issue'])
            log_path_migrated_system = os.sep + os.path.relpath(
                Defaults.get_migration_log_file(), self.root_path
            )
            with open(etc_issue_path, 'w') as issue_file:
                issue_file.write(
                    'Migration has failed, for further details see {0}'.format(
                        log_path_migrated_system
                    )
                )
            # report failed(1) return code
            with open(self.exit_code_file, 'w') as exit_code:
                exit_code.write('1{}'.format(os.linesep))
            self.log.error('Migration failed with: {0}'.format(issue))
            raise DistMigrationZypperException('Migration failed with: {0}'.format(issue))
        finally:
            self.duplicate_solver_test_case_data()

    def wait_for_repos_refresh(self, wait_cap):
        """
        Wait until all repositories refresh, for at most wait_cap seconds

        Retry 'zypper ref -f' on the migration root. The cap is checked after
        a failed attempt only, a running zypper call is not interrupted. On
        timeout an error is logged and the migration proceeds, this method
        never raises.
        """
        if wait_cap <= 0:
            self.log.info('Repository refresh disabled (repos_refresh_wait is 0)')
            return
        start = time.monotonic()
        attempt = 0
        while True:
            attempt += 1
            zypper_call = Zypper.run(
                Zypper.global_args() + ['--root', self.root_path, 'ref', '-f'],
                raise_on_error=False,
            )
            if zypper_call.success:
                if attempt > 1:
                    self.log.info('Repositories refreshed')
                return
            elapsed = time.monotonic() - start
            if elapsed >= wait_cap:
                message = 'Repository refresh failed after {0}s (cap {1}s), proceeding anyway'
                self.log.error(message.format(int(elapsed), wait_cap))
                return
            self.log.warning(
                'Repository refresh failed: attempt {0}, {1}s of {2}s, retrying in {3}s'.format(
                    attempt, int(elapsed), wait_cap, REFRESH_POLL_INTERVAL
                )
            )
            time.sleep(REFRESH_POLL_INTERVAL)

    def duplicate_solver_test_case_data(self):
        """
        We duplicate the created solver test case to cover both use cases
        a user looging into the migration system and wanting to see the
        solver case and a user expecting the solver case to be on the
        system that is/has being migrated.
        """
        test_case_dir = Defaults.get_zypper_solver_test_case_dir()

        if os.path.isdir(test_case_dir):
            target = os.sep.join([Defaults.get_system_root_path(), test_case_dir])
            Command.run(['cp', '-r', test_case_dir, target])

    def is_single_rpmtrans_requested(self):
        """
        Return the value of single_rpmtrans

        The value is read from the kernel command line argument:
        migration.single_rpmtrans=<value>
        """
        # The default is 0
        single_rpmtrans = '0'
        with open('/proc/cmdline', 'r') as f:
            cmdline = f.read()
        match = re.search(r'migration.single_rpmtrans=([\w]+)', cmdline)
        if match:
            value = match.group(1).lower()
            if value == 'true' or value == '1':
                single_rpmtrans = '1'
        return single_rpmtrans


def main():
    system = MigrateSystem()
    system.perform()
