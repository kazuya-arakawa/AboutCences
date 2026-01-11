"""GeoJSONファイル読み込み処理のインフラストラクチャ層"""
import geopandas as gpd
from typing import Optional, Tuple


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
        """
        gdf_main = gpd.read_file(main_path).rename(columns={'HubDist': '駅距離_main'})
        gdf_main = gdf_main[(gdf_main['KIGO_E'] == "E1") | (gdf_main['KIGO_E'].isnull())]

        gdf_top10 = gpd.read_file(top10_path).rename(columns={'HubDist': '駅距離_top10'})
        gdf_top10 = gdf_top10[(gdf_top10['KIGO_E'] == "E1") | (gdf_top10['KIGO_E'].isnull())]
        gdf_top10 = gdf_top10[['KEY_CODE', '駅距離_top10']]

        return gdf_main, gdf_top10
