import io
import logging
from unittest.mock import patch, Mock, MagicMock, call
from pytest import fixture, raises

from suse_migration_services.units.migrate import MigrateSystem, main
from suse_migration_services.defaults import Defaults
from suse_migration_services.migration_config import MigrationConfig
from suse_migration_services.exceptions import DistMigrationZypperException
from suse_migration_services.zypper import ZypperCall


class TestMigration(object):
    @patch.object(Defaults, 'get_migration_config_file')
    def setup(self, mock_get_migration_config_file):
        mock_get_migration_config_file.return_value = '../data/migration-config.yml'
        self.migration_config = MigrationConfig()
        mock_get_migration_config_file.return_value = '../data/migration-config-verbose.yml'
        self.migration_config_verbose = MigrationConfig()
        mock_get_migration_config_file.return_value = '../data/migration-config-zypper-dup.yml'
        self.migration_config_dup = MigrationConfig()
        mock_get_migration_config_file.return_value = '../data/migration-config-solver-case.yml'
        self.migration_config_solver_case = MigrationConfig()
        mock_get_migration_config_file.return_value = '../data/migration-config-zypper-args.yml'
        self.migration_config_zypper_args = MigrationConfig()

    @patch.object(Defaults, 'get_migration_config_file')
    def setup_method(self, cls, mock_get_migration_config_file):
        self.setup()

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch('suse_migration_services.defaults.Defaults.get_system_root_path')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_main_zypper_migration_plugin_raises(
        self,
        mock_MigrationConfig,
        mock_get_system_root_path,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        migration_config = Mock()
        migration_config.get_migration_product.return_value = 'product'
        migration_config.is_zypper_migration_plugin_requested.return_value = True
        mock_MigrationConfig.return_value = migration_config
        mock_Zypper_run.side_effect = Exception
        mock_get_system_root_path.return_value = '../data'
        mock_is_single_rpmtrans_requested.return_value = '0'
        with patch('builtins.open', create=True) as mock_open:
            mock_open.return_value = MagicMock(spec=io.IOBase)
            file_handle = mock_open.return_value.__enter__.return_value
            with raises(DistMigrationZypperException):
                main()

            assert mock_open.call_args_list == [
                call('../data/etc/issue', 'w'),
                call('/var/log/distro_migration.exitcode', 'w'),
            ]
            assert file_handle.write.call_args_list == [
                call(
                    'Migration has failed, for further details see {0}'.format(
                        '/var/log/distro_migration.log'
                    )
                ),
                call('1\n'),
            ]

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch.object(MigrationConfig, 'get_migration_product')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_main_zypper_migration_plugin_returns_with_no_migration_available(
        self,
        mock_MigrationConfig,
        mock_get_system_root_path,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        mock_is_single_rpmtrans_requested.return_value = '0'
        self.migration_config.is_zypper_migration_plugin_requested = Mock(return_value=True)
        mock_MigrationConfig.return_value = self.migration_config
        mock_get_system_root_path.return_value = 'SLES/15/x86_64'
        zypper_call = Mock()
        zypper_call.output = 'No migration available'
        mock_Zypper_run.return_value = zypper_call
        with patch('builtins.open', create=True):
            with raises(DistMigrationZypperException):
                main()

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch('suse_migration_services.defaults.Defaults.get_system_root_path')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_main_zypper_dup_raises(
        self,
        mock_MigrationConfig,
        mock_get_system_root_path,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        migration_config = Mock()
        migration_config.is_zypper_migration_plugin_requested.return_value = False
        mock_MigrationConfig.return_value = migration_config
        zypper_call = Mock()
        mock_Zypper_run.return_value = zypper_call
        mock_get_system_root_path.return_value = '../data'
        mock_is_single_rpmtrans_requested.return_value = '0'
        zypper_call.raise_if_failed.side_effect = Exception
        with patch('builtins.open', create=True):
            with raises(DistMigrationZypperException):
                main()

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch.object(MigrationConfig, 'get_migration_product')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_main_zypper_migration_plugin(
        self,
        mock_MigrationConfig,
        mock_get_system_root_path,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        mock_MigrationConfig.return_value = self.migration_config
        mock_get_system_root_path.return_value = 'SLES/15/x86_64'
        mock_is_single_rpmtrans_requested.return_value = '0'
        with patch('builtins.open', create=True) as mock_open:
            mock_open.return_value = MagicMock(spec=io.IOBase)
            file_handle = mock_open.return_value.__enter__.return_value
            main()

        mock_open.assert_called_once_with('/var/log/distro_migration.exitcode', 'w')
        file_handle.write.assert_called_once_with('0\n')
        mock_Zypper_run.assert_called_once_with(
            [
                'migration',
                '--no-verbose',
                '',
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
                'SLES/15/x86_64',
                '--root',
                '/system-root',
            ]
        )

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch.object(MigrationConfig, 'get_migration_product')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_main_zypper_migration_plugin_verbose(
        self,
        mock_MigrationConfig,
        mock_get_system_root_path,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        mock_MigrationConfig.return_value = self.migration_config_verbose
        mock_get_system_root_path.return_value = 'SLES/15/x86_64'
        mock_is_single_rpmtrans_requested.return_value = '0'
        with patch('builtins.open', create=True):
            main()
        mock_Zypper_run.assert_called_once_with(
            [
                'migration',
                '--verbose',
                '',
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
                'SLES/15/x86_64',
                '--root',
                '/system-root',
            ]
        )

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch.object(MigrationConfig, 'get_migration_product')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_main_zypper_migration_plugin_solver_case(
        self,
        mock_MigrationConfig,
        mock_get_system_root_path,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        mock_MigrationConfig.return_value = self.migration_config_solver_case
        mock_get_system_root_path.return_value = 'SLES/15/x86_64'
        mock_is_single_rpmtrans_requested.return_value = '0'
        with patch('builtins.open', create=True):
            main()
        mock_Zypper_run.assert_called_once_with(
            [
                'migration',
                '--no-verbose',
                '--debug-solver',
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
                'SLES/15/x86_64',
                '--root',
                '/system-root',
            ]
        )

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch('suse_migration_services.defaults.Defaults.get_system_root_path')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_main_zypper_migration_plugin_with_zypper_args(
        self,
        mock_MigrationConfig,
        mock_get_system_root_path,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        migration_config = Mock()
        migration_config.get_migration_product.return_value = 'SLES/15/x86_64'
        migration_config.is_zypper_migration_plugin_requested.return_value = True
        migration_config.get_preserve_info.return_value = False
        migration_config.is_verbosity_requested.return_value = False
        migration_config.is_zypp_solver_test_case_requested.return_value = False
        migration_config.get_zypper_migrate_args.return_value = [
            '--no-allow-vendor-change',
            '--dry-run',
        ]
        mock_MigrationConfig.return_value = migration_config
        mock_get_system_root_path.return_value = '/system-root'
        mock_is_single_rpmtrans_requested.return_value = '0'
        zypper_call = Mock()
        zypper_call.output = ''
        mock_Zypper_run.return_value = zypper_call
        with patch('builtins.open', create=True):
            main()
        mock_Zypper_run.assert_called_once_with(
            [
                'migration',
                '--no-verbose',
                '',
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
                'SLES/15/x86_64',
                '--root',
                '/system-root',
                '--no-allow-vendor-change',
                '--dry-run',
            ]
        )

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    @patch('suse_migration_services.zypper.MigrationConfig')
    def test_main_zypper_dup(
        self,
        mock_zypper_MigrationConfig,
        mock_MigrationConfig,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        mock_zypper_MigrationConfig.return_value.are_cd_repos_requested.return_value = False
        mock_MigrationConfig.return_value = self.migration_config_dup
        zypper_call = Mock()
        mock_Zypper_run.return_value = zypper_call
        mock_is_single_rpmtrans_requested.return_value = '0'
        with patch('builtins.open', create=True):
            main()
        mock_Zypper_run.assert_called_once_with(
            [
                '--no-cd',
                '--non-interactive',
                '--gpg-auto-import-keys',
                '--root',
                '/system-root',
                'dup',
                '--auto-agree-with-licenses',
                '--allow-vendor-change',
                '--download',
                'in-advance',
                '--replacefiles',
                '--allow-downgrade',
            ],
            raise_on_error=False,
        )
        zypper_call.raise_if_failed.assert_called_once()

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    @patch('suse_migration_services.zypper.MigrationConfig')
    def test_main_zypper_dup_with_cd_repos(
        self,
        mock_zypper_MigrationConfig,
        mock_MigrationConfig,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        mock_zypper_MigrationConfig.return_value.are_cd_repos_requested.return_value = True
        mock_MigrationConfig.return_value = self.migration_config_dup
        zypper_call = Mock()
        mock_Zypper_run.return_value = zypper_call
        mock_is_single_rpmtrans_requested.return_value = '0'
        with patch('builtins.open', create=True):
            main()
        mock_Zypper_run.assert_called_once_with(
            [
                '--non-interactive',
                '--gpg-auto-import-keys',
                '--root',
                '/system-root',
                'dup',
                '--auto-agree-with-licenses',
                '--allow-vendor-change',
                '--download',
                'in-advance',
                '--replacefiles',
                '--allow-downgrade',
            ],
            raise_on_error=False,
        )
        zypper_call.raise_if_failed.assert_called_once()

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.log_env')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    @patch('suse_migration_services.zypper.MigrationConfig')
    @patch('os.path.isdir')
    @patch('suse_migration_services.units.migrate.Command.run')
    def test_main_zypper_dup_with_solver_test_case(
        self,
        mock_Command_run,
        mock_os_path_isdir,
        mock_zypper_MigrationConfig,
        mock_MigrationConfig,
        mock_update_env,
        mock_log_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        mock_os_path_isdir.return_value = True
        mock_MigrationConfig.return_value = self.migration_config_dup
        zypper_call = Mock()
        mock_Zypper_run.return_value = zypper_call
        mock_is_single_rpmtrans_requested.return_value = '0'
        with patch('builtins.open', create=True):
            main()
        mock_Command_run.assert_called_once_with(
            [
                'cp',
                '-r',
                '/var/log/zypper.solverTestCase',
                '/system-root//var/log/zypper.solverTestCase',
            ]
        )

    @patch('builtins.open', new_callable=MagicMock)
    @patch('suse_migration_services.logger.Logger.setup')
    def test_is_single_rpmtrans_requested(self, mock_logger_setup, mock_open):
        system = MigrateSystem()
        # Test case 1: migration.single_rpmtrans is not present
        mock_open.return_value.__enter__.return_value.read.return_value = (
            'BOOT_IMAGE=/boot/vmlinuz-5.3.18-150300.59.87-default root=/dev/sda2'
        )
        assert system.is_single_rpmtrans_requested() == '0'

        # Test case 2: migration.single_rpmtrans=true
        mock_open.return_value.__enter__.return_value.read.return_value = (
            'BOOT_IMAGE=/boot/vmlinuz-5.3.18-150300.59.87-default migration.single_rpmtrans=true'
        )
        assert system.is_single_rpmtrans_requested() == '1'

        # Test case 3: migration.single_rpmtrans=1
        mock_open.return_value.__enter__.return_value.read.return_value = (
            'BOOT_IMAGE=/boot/vmlinuz-5.3.18-150300.59.87-default migration.single_rpmtrans=1'
        )
        assert system.is_single_rpmtrans_requested() == '1'

        # Test case 4: migration.single_rpmtrans=false
        mock_open.return_value.__enter__.return_value.read.return_value = (
            'BOOT_IMAGE=/boot/vmlinuz-5.3.18-150300.59.87-default migration.single_rpmtrans=false'
        )
        assert system.is_single_rpmtrans_requested() == '0'

        # Test case 5: migration.single_rpmtrans=0
        mock_open.return_value.__enter__.return_value.read.return_value = (
            'BOOT_IMAGE=/boot/vmlinuz-5.3.18-150300.59.87-default migration.single_rpmtrans=0'
        )
        assert system.is_single_rpmtrans_requested() == '0'

        # Test case 6: migration.single_rpmtrans with unexpected value
        mock_open.return_value.__enter__.return_value.read.return_value = 'BOOT_IMAGE=/boot/vmlinuz-5.3.18-150300.59.87-default migration.single_rpmtrans=unexpected'
        assert system.is_single_rpmtrans_requested() == '0'

    @patch.object(MigrateSystem, 'wait_for_repos_refresh')
    @patch('suse_migration_services.units.migrate.MigrateSystem.is_single_rpmtrans_requested')
    @patch('suse_migration_services.logger.Logger.setup')
    @patch('suse_migration_services.zypper.Zypper.run')
    @patch('suse_migration_services.defaults.Defaults.update_env')
    @patch('suse_migration_services.zypper.MigrationConfig')
    @patch('suse_migration_services.units.migrate.MigrationConfig')
    def test_perform_waits_for_repos_refresh_before_migration(
        self,
        mock_MigrationConfig,
        mock_zypper_MigrationConfig,
        mock_update_env,
        mock_Zypper_run,
        mock_logger_setup,
        mock_is_single_rpmtrans_requested,
        mock_wait_for_repos_refresh,
    ):
        call_order = []
        mock_zypper_MigrationConfig.return_value.are_cd_repos_requested.return_value = False
        mock_MigrationConfig.return_value = self.migration_config_dup
        mock_is_single_rpmtrans_requested.return_value = '0'

        def fake_wait_for_repos_refresh(*args):
            call_order.append('refresh')

        def fake_zypper_run(*args, **kwargs):
            call_order.append('migration')
            return Mock()

        mock_wait_for_repos_refresh.side_effect = fake_wait_for_repos_refresh
        mock_Zypper_run.side_effect = fake_zypper_run
        with patch('builtins.open', create=True):
            main()
        assert call_order == ['refresh', 'migration']
        mock_wait_for_repos_refresh.assert_called_once_with(300)


class TestWaitForReposRefresh(object):
    @fixture(autouse=True)
    def inject_fixtures(self, caplog):
        self._caplog = caplog

    @patch('suse_migration_services.units.migrate.time')
    @patch('suse_migration_services.zypper.Zypper.global_args')
    @patch('suse_migration_services.zypper.Zypper.run')
    def test_wait_for_repos_refresh_first_attempt_succeeds(
        self, mock_Zypper_run, mock_Zypper_global_args, mock_time
    ):
        mock_Zypper_global_args.return_value = ['--non-interactive']
        mock_Zypper_run.return_value = ZypperCall(
            ['ref', '-f'], 'zypper ref -f', Mock(returncode=0, output='')
        )
        mock_time.monotonic.side_effect = [0.0]
        with patch('suse_migration_services.logger.Logger.setup'):
            system = MigrateSystem()
        with self._caplog.at_level(logging.INFO):
            system.wait_for_repos_refresh(300)
        mock_Zypper_run.assert_called_once_with(
            ['--non-interactive', '--root', '/system-root', 'ref', '-f'],
            raise_on_error=False,
        )
        mock_time.sleep.assert_not_called()
        assert self._caplog.records == []

    @patch('suse_migration_services.units.migrate.time')
    @patch('suse_migration_services.zypper.Zypper.global_args')
    @patch('suse_migration_services.zypper.Zypper.run')
    def test_wait_for_repos_refresh_retries_until_success(
        self, mock_Zypper_run, mock_Zypper_global_args, mock_time
    ):
        mock_Zypper_global_args.return_value = ['--non-interactive']
        mock_Zypper_run.side_effect = [
            ZypperCall(['ref', '-f'], 'zypper ref -f', Mock(returncode=1, output='')),
            ZypperCall(['ref', '-f'], 'zypper ref -f', Mock(returncode=0, output='')),
        ]
        mock_time.monotonic.side_effect = [0.0, 4.0]
        with patch('suse_migration_services.logger.Logger.setup'):
            system = MigrateSystem()
        with self._caplog.at_level(logging.INFO):
            system.wait_for_repos_refresh(300)
        assert mock_Zypper_run.call_count == 2
        mock_time.sleep.assert_called_once_with(5)
        assert [record.levelname for record in self._caplog.records] == ['WARNING', 'INFO']
        assert 'attempt 1, 4s of 300s, retrying in 5s' in self._caplog.text
        assert 'Repositories refreshed' in self._caplog.text

    @patch('suse_migration_services.units.migrate.time')
    @patch('suse_migration_services.zypper.Zypper.global_args')
    @patch('suse_migration_services.zypper.Zypper.run')
    def test_wait_for_repos_refresh_gives_up_at_cap(
        self, mock_Zypper_run, mock_Zypper_global_args, mock_time
    ):
        mock_Zypper_global_args.return_value = ['--non-interactive']
        mock_Zypper_run.return_value = ZypperCall(
            ['ref', '-f'], 'zypper ref -f', Mock(returncode=1, output='')
        )
        with patch('suse_migration_services.logger.Logger.setup'):
            system = MigrateSystem()
        # start at 0s and then 5s, 10s, ... 300s
        mock_time.monotonic.side_effect = [0.0] + [5.0 * tick for tick in range(1, 61)]
        with self._caplog.at_level(logging.INFO):
            system.wait_for_repos_refresh(300)
        # one attempt at 0s plus one per elapsed 5s step up to the cap
        assert mock_Zypper_run.call_count == 60
        # no sleep after the attempt that reached the cap
        assert mock_time.sleep.call_count == 59
        mock_time.sleep.assert_called_with(5)
        levels = [record.levelname for record in self._caplog.records]
        assert levels.count('ERROR') == 1
        assert 'after 300s (cap 300s), proceeding anyway' in self._caplog.text

    @patch('suse_migration_services.units.migrate.time')
    @patch('suse_migration_services.zypper.Zypper.global_args')
    @patch('suse_migration_services.zypper.Zypper.run')
    def test_wait_for_repos_refresh_accepts_returncode_above_100(
        self, mock_Zypper_run, mock_Zypper_global_args, mock_time
    ):
        mock_Zypper_global_args.return_value = ['--non-interactive']
        mock_Zypper_run.return_value = ZypperCall(
            ['ref', '-f'], 'zypper ref -f', Mock(returncode=102, output='')
        )
        assert mock_Zypper_run.return_value.success is True
        mock_time.monotonic.side_effect = [0.0]
        with patch('suse_migration_services.logger.Logger.setup'):
            system = MigrateSystem()
        with self._caplog.at_level(logging.INFO):
            system.wait_for_repos_refresh(300)
        mock_Zypper_run.assert_called_once()
        mock_time.sleep.assert_not_called()
        assert self._caplog.records == []

    @patch('suse_migration_services.units.migrate.time')
    @patch('suse_migration_services.zypper.Zypper.global_args')
    @patch('suse_migration_services.zypper.Zypper.run')
    def test_wait_for_repos_refresh_zero_cap_is_skipped(
        self, mock_Zypper_run, mock_Zypper_global_args, mock_time
    ):
        mock_Zypper_global_args.return_value = ['--non-interactive']
        mock_Zypper_run.return_value = ZypperCall(
            ['ref', '-f'], 'zypper ref -f', Mock(returncode=1, output='')
        )
        with patch('suse_migration_services.logger.Logger.setup'):
            system = MigrateSystem()
        with self._caplog.at_level(logging.INFO):
            system.wait_for_repos_refresh(0)
        mock_Zypper_run.assert_not_called()
        mock_time.sleep.assert_not_called()
        assert 'Repository refresh disabled (repos_refresh_wait is 0)' in self._caplog.text
