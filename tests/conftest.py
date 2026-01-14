"""pytest設定とフィクスチャ"""
import pytest
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture(scope="session")
def test_data_dir():
    """テストデータディレクトリのパスを返す"""
    return project_root / "test_data"


@pytest.fixture(scope="function")
def setup_test_config(test_data_dir):
    """テスト用の設定をセットアップ"""
    import src.config.config as config_module
    import importlib
    
    # 元の設定を保存
    original_base_dir = config_module.ApplicationSettings.BASE_DIR
    original_base_dir_nkdx = config_module.ApplicationSettings.BASE_DIR_NKDX
    original_paths = config_module.ApplicationSettings.PATHS.copy()
    
    # Windowsパス形式に変換
    base_dir = str(test_data_dir / "jyutaku_jyuyo").replace('\\', '/')
    base_dir_nkdx = str(test_data_dir / "nkdx").replace('\\', '/')
    
    # テスト用設定に変更
    config_module.ApplicationSettings.BASE_DIR = base_dir
    config_module.ApplicationSettings.BASE_DIR_NKDX = base_dir_nkdx
    config_module.ApplicationSettings.PATHS = {
        'census_xlsx': f'{base_dir}/data/population_data/全国_市町村_2020国勢調査転入出数.xlsx',
        'future_pop_xlsx': f'{base_dir}/data/population_data/全国_市町村_将来人口予測.xlsx',
        'output_csv': f'{base_dir}/results/市区町村将来流入人口/全国_市区町村_将来流入人口.csv'
    }
    
    # 後方互換性エイリアスも更新
    config_module.BASE_DIR = base_dir
    config_module.BASE_DIR_NKDX = base_dir_nkdx
    config_module.PATHS = config_module.ApplicationSettings.PATHS
    
    # モジュールを再読み込みして設定を反映
    import src.application.city_level_processor as city_module
    import src.application.town_level_processor as town_module
    importlib.reload(city_module)
    importlib.reload(town_module)
    
    yield config_module
    
    # テスト後に元の設定に戻す
    config_module.ApplicationSettings.BASE_DIR = original_base_dir
    config_module.ApplicationSettings.BASE_DIR_NKDX = original_base_dir_nkdx
    config_module.ApplicationSettings.PATHS = original_paths
    config_module.BASE_DIR = original_base_dir
    config_module.BASE_DIR_NKDX = original_base_dir_nkdx
    config_module.PATHS = original_paths
    
    # モジュールを再読み込み
    importlib.reload(city_module)
    importlib.reload(town_module)


@pytest.fixture(scope="session")
def ensure_test_data(test_data_dir):
    """テストデータが存在することを確認し、なければ作成"""
    from tests.fixtures.create_dummy_data import (
        create_census_excel,
        create_future_population_excel,
        create_town_census_csv,
        create_town_future_population_csv,
        create_geojson_files
    )
    
    # 必要なダミーデータを作成
    try:
        create_census_excel(test_data_dir)
        create_future_population_excel(test_data_dir)
        create_town_census_csv(test_data_dir, "東京都")
        create_town_future_population_csv(test_data_dir, "東京都")
        create_geojson_files(test_data_dir, "東京都")
    except Exception as e:
        # 既に存在する場合はスキップ
        pass
    
    yield
    
    # クリーンアップは行わない（テストデータは保持）
