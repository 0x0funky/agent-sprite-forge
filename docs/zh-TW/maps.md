# 地圖

[README](../../README.zh-TW.md) · [English](../maps.md) | 繁體中文

`generate2dmap` 做的是地圖而不是單一 sprite：手繪風分層地圖（只有地面的底圖、佈置好的參考圖、prop pack，再擷取出有錨點的透明道具）、tiles 與 autotiles、橫向捲軸關卡與 HD-2D 戰鬥背景。碰撞、可達性與出口都由資料推導（`map_bundle.v2`、`map_nav.py`），可匯出 Tiled、Godot 4 與 LDtk，並有可以走動的單檔 HTML 預覽。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-base.png" alt="只有地面的賽博龐克運河底圖" width="260" />
      <br />
      <strong>只有地面的底圖</strong>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-dressed-reference.png" alt="佈置好的賽博龐克運河參考圖" width="260" />
      <br />
      <strong>佈置好的參考圖</strong>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-prop-pack.png" alt="生成的 3x3 賽博龐克運河 prop pack" width="260" />
      <br />
      <strong>3x3 prop pack</strong>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-layered-preview.png" alt="分層的賽博龐克運河地圖，道具依 y 排序" width="760" />
  <br />
  <strong>分層地圖：有錨點的道具依各自的地面線排序</strong>
</p>
