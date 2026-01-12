"""テスト用メインスクリプト（設定パスを一時的に変更）"""
import sys
from pathlib import Path

# 設定ファイルのパスを一時的に変更（インポート前に実行）
project_root = Path(__file__).parent
test_data_dir = project_root / "test_data"

# 設定を変更（モジュールレベルで直接変更）
import src.config.config as config_module

# Windowsパス形式に変換
base_dir = str(test_data_dir / "jyutaku_jyuyo").replace('\\', '/')
base_dir_nkdx = str(test_data_dir / "nkdx").replace('\\', '/')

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

# メイン処理をインポートして実行（設定変更後）
from main import main

if __name__ == "__main__":
    print("=" * 60)
    print("テスト実行を開始します...")
    print(f"BASE_DIR: {config_module.ApplicationSettings.BASE_DIR}")
    print(f"BASE_DIR_NKDX: {config_module.ApplicationSettings.BASE_DIR_NKDX}")
    print("=" * 60)
    try:
        main()
        print("\n" + "=" * 60)
        print("[OK] テスト実行が正常に完了しました！")
        print("=" * 60)
    except Exception as e:
        print("\n" + "=" * 60)
        print(f"[ERROR] エラーが発生しました: {e}")
        import traceback
        traceback.print_exc()
        print("=" * 60)
        sys.exit(1)
