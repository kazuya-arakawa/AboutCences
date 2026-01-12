"""町丁目レベルの将来流入人口計算処理のアプリケーション層"""
import pandas as pd
import numpy as np
import os
from typing import Dict, Optional

from ..config.config import ApplicationSettings, ColumnDefinitions

# 後方互換性のためのエイリアス
BASE_DIR = ApplicationSettings.BASE_DIR
BASE_DIR_NKDX = ApplicationSettings.BASE_DIR_NKDX
DEFAULT_THRESHOLD_DIST = ApplicationSettings.DEFAULT_THRESHOLD_DIST
DEFAULT_REDISTRIBUTION_RATE = ApplicationSettings.DEFAULT_REDISTRIBUTION_RATE
DEFAULT_WEIGHTS = ApplicationSettings.DEFAULT_WEIGHTS
SourceColumns = ColumnDefinitions.SourceColumns
from ..infra.csv_reader import CsvReader
from ..infra.geojson_reader import GeoJsonReader
from ..infra.file_writer import FileWriter
from ..infra.data_cleaner import DataCleaner
from ..domain.calculators import FlowRateCalculator, RedistributionCalculator


class TownLevelProcessor:
    """町丁目レベルの将来流入人口を計算するユースケース"""

    def __init__(self):
        self.csv_reader = CsvReader()
        self.geojson_reader = GeoJsonReader()
        self.file_writer = FileWriter()
        self.data_cleaner = DataCleaner()
        self.flow_calculator = FlowRateCalculator()
        self.redist_calculator = RedistributionCalculator()

    def process(
        self,
        area: str,
        base_dir: str = BASE_DIR_NKDX,
        jyutaku_dir: str = BASE_DIR,
        threshold_dist: float = DEFAULT_THRESHOLD_DIST,
        redistribution_rate: float = DEFAULT_REDISTRIBUTION_RATE,
        weights: Dict[str, float] = None
    ) -> Optional[pd.DataFrame]:
        """
        町丁目レベルの将来流入人口を計算
        
        Args:
            area: 都道府県名
            base_dir: ベースディレクトリ
            jyutaku_dir: 住宅需要ディレクトリ
            threshold_dist: 閾値距離
            redistribution_rate: 再配分率
            weights: 重み設定
        
        Returns:
            計算結果のデータフレーム
        """
        if weights is None:
            weights = DEFAULT_WEIGHTS

        # 1. 町丁目将来人口予測データ作成
        df_future_pop = self._process_town_future_population(area, base_dir, jyutaku_dir)
        if df_future_pop is None:
            return None

        # 2. 町丁目将来流入人口予測
        df_result = self._process_town_inflow(
            area, jyutaku_dir, threshold_dist, redistribution_rate, weights, df_future_pop
        )

        return df_result

    def _process_town_future_population(
        self,
        area: str,
        base_dir: str,
        jyutaku_dir: str
    ) -> Optional[pd.DataFrame]:
        """町丁目将来人口予測データ作成"""
        input_dir = f'{base_dir}/task2_labor_pred/data/将来人口推計_小地域/{area}/町丁目'
        output_path = f'{jyutaku_dir}/results/町丁目将来人口/{area}_町丁目_将来人口予測.csv'

        combined_df = self.csv_reader.load_town_future_population_files(input_dir, area)
        if combined_df is None:
            return None

        # マルチインデックスカラムのクリーニング
        combined_df = self.data_cleaner.clean_multi_index_columns(combined_df)

        # フィルタリングとキー生成
        if SourceColumns.CITY_CODE in combined_df.columns:
            combined_df = combined_df[combined_df[SourceColumns.CITY_CODE].astype(str) != '総数'].copy()
        combined_df['KEY'] = combined_df.apply(self.data_cleaner.generate_town_key, axis=1)

        # 数値変換と差分計算
        target_cols = ['令和22年（人口・総数）_総数', '令和2年（人口・総数）_総数']
        combined_df = self.data_cleaner.convert_to_numeric(combined_df, target_cols)
        combined_df['R22_R2差分'] = (
            combined_df['令和22年（人口・総数）_総数'] - combined_df['令和2年（人口・総数）_総数']
        )

        # 結果保存
        self.file_writer.write_csv(combined_df, output_path)
        print(f"✅ 完了: {area}の結果を保存しました -> {output_path}")

        return combined_df

    def _process_town_inflow(
        self,
        area: str,
        jyutaku_dir: str,
        threshold_dist: float,
        redistribution_rate: float,
        weights: Dict[str, float],
        df_future_pop: pd.DataFrame
    ) -> pd.DataFrame:
        """町丁目将来流入人口予測処理"""
        paths = {
            'machi_chome_actual': f'{jyutaku_dir}/data/population_data/{area}/{area}_町丁目_2020国勢調査人口.csv',
            'future_pop_machi': f'{jyutaku_dir}/results/町丁目将来人口/{area}_町丁目_将来人口予測.csv',
            'future_inflow_city': f'{jyutaku_dir}/results/市区町村将来流入人口/全国_市区町村_将来流入人口.csv',
            'geo_main': f'{jyutaku_dir}/data/geo_data/{area}/center_to_station_{area}_投影座標系.geojsons',
            'geo_top10': f'{jyutaku_dir}/data/geo_data/{area}/center_to_top10station_{area}_投影座標系.geojsons',
            'output_dir': f'{jyutaku_dir}/results/町丁目将来流入人口/X{weights["pop"]}Y{threshold_dist}Z{redistribution_rate}'
        }

        # データ読み込み
        df_actual = self.csv_reader.load_machi_chome_actual(paths['machi_chome_actual'])
        df_future_machi = self.csv_reader.read_csv(paths['future_pop_machi'], dtype={'KEY': str})
        df_future_city = self.csv_reader.read_csv(paths['future_inflow_city'])

        # 市区町村プールデータの準備
        df_city_pool = df_future_city[df_future_city['都道府県_y'] == area].copy()
        df_city_pool = df_city_pool.rename(columns={
            '転入数_2020年': '2020プール人口',
            '転入数_2040年': '2040プール人口'
        })[['市区町村', '2020プール人口', '2040プール人口']]

        # データマージ
        df_base = df_future_machi.merge(df_actual, left_on='KEY', right_on='key', how='left')
        if SourceColumns.CITY_NAME in df_base.columns:
            df_base = df_base.merge(df_city_pool, left_on=SourceColumns.CITY_NAME, right_on='市区町村', how='left')

        # 駅距離データ
        gdf_main, gdf_top10 = self.geojson_reader.load_station_distance_data(
            paths['geo_main'], paths['geo_top10']
        )
        df_geo = gdf_main.merge(gdf_top10, on='KEY_CODE', how='left')
        df_merged = df_geo.merge(df_base, left_on='KEY_CODE', right_on='KEY', how='inner')

        # 駅距離分配率の計算
        for sfx in ['main', 'top10']:
            df_merged = self.flow_calculator.calculate_influence_rate(
                df_merged, f'駅距離_{sfx}', sfx, threshold_dist
            )

        # 2020実績分配率の計算
        df_merged['2020実績分配率'] = (
            df_merged['2020年流入実績'] / df_merged['2020プール人口']
        ).fillna(0)

        # 合成分配率と流入人口の計算
        for sfx in ['main', 'top10']:
            weighted_score = (
                weights['pop'] * df_merged['2020実績分配率'] +
                weights[sfx] * df_merged[f'駅距離分配率_{sfx}']
            )
            city_name_col = SourceColumns.CITY_NAME if SourceColumns.CITY_NAME in df_merged.columns else '市区町村名'
            city_group_sum = weighted_score.groupby(df_merged[city_name_col]).transform('sum').replace(0, np.nan)
            df_merged[f'final_rate_{sfx}'] = (weighted_score / city_group_sum).fillna(0)
            df_merged[f'実駅_{sfx}_流入人口'] = df_merged['2040プール人口'] * df_merged[f'final_rate_{sfx}']

        # 人口増減調整
        df_final = self.redist_calculator.apply_weighted_redistribution(
            df_merged, '実駅_main_流入人口', redistribution_rate
        )
        df_final = self.redist_calculator.apply_weighted_redistribution(
            df_final, '実駅_top10_流入人口', redistribution_rate
        )

        # データ欠損処理（暫定）
        df_final = df_final.fillna(0)

        # 流入人口差分計算
        df_final['2040予測-2020実績流入人口'] = (
            df_final['実駅_top10_流入人口_人口増減調整'] - df_final['2020年流入実績']
        )

        # 出力カラムの選択
        output_cols = [
            'KEY', '町丁字名', '市区町村名', '令和2年（人口・総数）_総数', '令和22年（人口・総数）_総数',
            'R22_R2差分', '2020年流入実績', '実駅_main_流入人口_人口増減調整',
            '実駅_top10_流入人口_人口増減調整', '2040予測-2020実績流入人口',
            '2020プール人口', '2040プール人口', '駅距離分配率_main', '駅距離分配率_top10',
        ]

        # 結果保存
        output_path = os.path.join(paths['output_dir'], f'{area}_合成分配率_町丁目将来流入人口.csv')
        os.makedirs(paths['output_dir'], exist_ok=True)
        self.file_writer.write_csv(df_final[output_cols], output_path)
        print("[OK] すべての処理が完了し、結果を保存しました。")

        return df_final[output_cols]
