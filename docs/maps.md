# Maps

[README](../README.md) · English | [繁體中文](./zh-TW/maps.md)

`generate2dmap` makes maps instead of isolated sprites: painted layered maps (a ground-only base, a dressed reference, a prop pack, then anchored transparent props), tiles and autotiles, side-scroll stages and HD-2D battle plates. Collision, reachability and exits come from data (`map_bundle.v2`, `map_nav.py`), with exports to Tiled, Godot 4 and LDtk and a single-file walkable HTML preview.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-base.png" alt="Ground-only cyberpunk canal base map" width="260" />
      <br />
      <strong>Ground-only base</strong>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-dressed-reference.png" alt="Dressed cyberpunk canal reference map" width="260" />
      <br />
      <strong>Dressed reference</strong>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-prop-pack.png" alt="Generated 3x3 cyberpunk canal prop pack" width="260" />
      <br />
      <strong>3x3 prop pack</strong>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cyber-canal-layered-preview.png" alt="Layered cyberpunk canal map with y-sorted props" width="760" />
  <br />
  <strong>The layered map: anchored props sorted on their ground lines</strong>
</p>
