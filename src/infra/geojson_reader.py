"""GeoJSONファイル読み込み処理のインフラストラクチャ層"""
import geopandas as gpd
from typing import Optional, Tuple
from ..config.column_definitions import SourceColumns


class GeoJsonReader:
    """GeoJSONファイルを読み込むためのリーダークラス"""

    @staticmethod
    def read_file(path: str, **kwargs) -> gpd.GeoDataFrame:
        """
        GeoJSONファイルを読み込む
        
        Args:
            path: GeoJSONファイルのパス
            **kwargs: geopandas.read_fileに渡す追加引数
        
        Returns:
            読み込んだGeoDataFrame
        """
        return gpd.read_file(path, **kwargs)

    @staticmethod
    def load_station_distance_data(
        main_path: str,
        top10_path: str
    ) -> Tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
        """
        駅距離データ（メインとトップ10）を読み込む
        
        Args:
            main_path: メイン駅距離データのパス
            top10_path: トップ10駅距離データのパス
        
        Returns:
            (gdf_main, gdf_top10) のタプル
            
        Raises:
            ValueError: 必須カラムが存在しない場合
        """
        gdf_main = gpd.read_file(main_path)
        
        # 必須カラムの存在確認
        if SourceColumns.HUB_DIST not in gdf_main.columns:
            raise ValueError(
                f"メイン駅距離データに必須カラム '{SourceColumns.HUB_DIST}' が存在しません。"
                f"利用可能なカラム: {list(gdf_main.columns)[:10]}"
            )
        
        gdf_main = gdf_main.rename(columns={SourceColumns.HUB_DIST: '駅距離_main'})
        
        # フィルタリング（KIGO_Eが存在する場合のみ）
        if SourceColumns.KIGO_E in gdf_main.columns:
            gdf_main = gdf_main[
                (gdf_main[SourceColumns.KIGO_E] == SourceColumns.KIGO_E_VALUE) |
                (gdf_main[SourceColumns.KIGO_E].isnull())
            ]
        
        gdf_top10 = gpd.read_file(top10_path)
        
        # 必須カラムの存在確認
        if SourceColumns.HUB_DIST not in gdf_top10.columns:
            raise ValueError(
                f"トップ10駅距離データに必須カラム '{SourceColumns.HUB_DIST}' が存在しません。"
                f"利用可能なカラム: {list(gdf_top10.columns)[:10]}"
            )
        if SourceColumns.KEY_CODE not in gdf_top10.columns:
            raise ValueError(
                f"トップ10駅距離データに必須カラム '{SourceColumns.KEY_CODE}' が存在しません。"
                f"利用可能なカラム: {list(gdf_top10.columns)[:10]}"
            )
        
        gdf_top10 = gdf_top10.rename(columns={SourceColumns.HUB_DIST: '駅距離_top10'})
        
        # フィルタリング（KIGO_Eが存在する場合のみ）
        if SourceColumns.KIGO_E in gdf_top10.columns:
            gdf_top10 = gdf_top10[
                (gdf_top10[SourceColumns.KIGO_E] == SourceColumns.KIGO_E_VALUE) |
                (gdf_top10[SourceColumns.KIGO_E].isnull())
            ]
        
        gdf_top10 = gdf_top10[[SourceColumns.KEY_CODE, '駅距離_top10']]

        return gdf_main, gdf_top10
