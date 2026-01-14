"""メインエントリーポイント"""
from src.application.city_level_processor import CityLevelProcessor
from src.application.town_level_processor import TownLevelProcessor
from src.config.config import ApplicationSettings

TARGET_PREFECTURES = ApplicationSettings.TARGET_PREFECTURES
DEFAULT_THRESHOLD_DIST = ApplicationSettings.DEFAULT_THRESHOLD_DIST
BASE_DIR = ApplicationSettings.BASE_DIR
BASE_DIR_NKDX = ApplicationSettings.BASE_DIR_NKDX


def main():
    """メイン処理"""
    # 市区町村レベルの処理
    print("市区町村レベルの処理を開始します...")
    city_processor = CityLevelProcessor()
    df_city_result = city_processor.process()
    print(f"市区町村レベルの処理が完了しました。行数: {len(df_city_result)}")

    # 町丁目レベルの処理
    print("\n町丁目レベルの処理を開始します...")
    town_processor = TownLevelProcessor()

    # パラメータ設定
    Z = [0.15, 0.30, 0.50]
    X = [0.5, 0.8, 0.9]

    for area in TARGET_PREFECTURES:
        print(f"\n{area}の処理を開始します...")
        for z in Z:
            for x in X:
                town_processor.process(
                    area=area,
                    base_dir=BASE_DIR_NKDX,
                    jyutaku_dir=BASE_DIR,
                    threshold_dist=DEFAULT_THRESHOLD_DIST,
                    redistribution_rate=z,
                    weights={'pop': x, 'main': 1-x, 'top10': 1-x}
                )
        print(f"{area}の処理が完了しました。")


if __name__ == "__main__":
    main()
