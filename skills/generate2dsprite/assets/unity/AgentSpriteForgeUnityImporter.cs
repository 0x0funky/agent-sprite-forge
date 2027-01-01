#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.U2D.Sprites;
using UnityEngine;

namespace AgentSpriteForge.Editor
{
    /// <summary>
    /// Imports a sprite sheet JSON exported by Agent Sprite Forge (<c>export_engine.py --target unity</c>,
    /// schema <c>generate2dsprite.unity_sprites.v1</c>): configures the PNG's <see cref="TextureImporter"/>,
    /// slices sprites via <see cref="ISpriteEditorDataProvider"/> with stable sprite IDs across re-imports,
    /// and creates or updates one <see cref="AnimationClip"/> per exported clip.
    ///
    /// Place this script inside an <c>Editor/</c> folder in your Unity project (for example
    /// <c>Assets/Editor/AgentSpriteForgeUnityImporter.cs</c>). Requires Unity's 2D Sprite package
    /// (<c>com.unity.2d.sprite</c>).
    ///
    /// Note: This script has not been run in a Unity editor; no Unity version is listed as tested.
    /// </summary>
    public static class AgentSpriteForgeUnityImporter
    {
        public const string ExpectedSchema = "generate2dsprite.unity_sprites.v1";
        private const string MenuPath = "Tools/Agent Sprite Forge/Import Unity Sprite Sheet...";
        private const float DefaultFrameRate = 60f;

        private static readonly int[] ValidMaxTextureSizes =
        {
            32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384
        };

        [Serializable]
        public class UnitySpriteSheetData
        {
            public string schema;
            public string name;
            public string image;
            public int[] atlas_size;
            public int[] frame_size;
            public float pixels_per_unit;
            public string filter_mode;
            public float[] pivot;
            public UnitySpriteData[] sprites;
            public UnityClipData[] clips;
        }

        [Serializable]
        public class UnitySpriteData
        {
            public string name;
            public UnityRectData rect;
            public float[] pivot;
            public float pixels_per_unit;
        }

        [Serializable]
        public class UnityRectData
        {
            public int x;
            public int y;
            public int w;
            public int h;
        }

        [Serializable]
        public class UnityClipData
        {
            public string name;
            public bool loop;
            public string loop_policy;
            public UnityClipFrameData[] frames;
        }

        [Serializable]
        public class UnityClipFrameData
        {
            public string sprite;
            public int duration_ms;
        }

        [MenuItem(MenuPath)]
        public static void ImportMenu()
        {
            string jsonAssetPath = GetSelectedJsonAssetPath();
            if (string.IsNullOrEmpty(jsonAssetPath))
            {
                string startDirectory = GetSelectedFolderFullPath() ?? Application.dataPath;
                string pickedPath = EditorUtility.OpenFilePanel(
                    "Import Agent Sprite Forge Unity Sprite Sheet",
                    startDirectory,
                    "json"
                );
                if (string.IsNullOrEmpty(pickedPath))
                {
                    return;
                }

                jsonAssetPath = FullPathToAssetPath(pickedPath);
                if (string.IsNullOrEmpty(jsonAssetPath))
                {
                    ReportError(
                        "The selected JSON must be inside this Unity project's Assets folder. " +
                        "Copy the exported unity/ folder into Assets/ first. Got: '" + pickedPath + "'."
                    );
                    return;
                }
            }

            ImportFromAssetPath(jsonAssetPath);
        }

        public static bool ImportFromAssetPath(string jsonAssetPath)
        {
            if (string.IsNullOrEmpty(jsonAssetPath))
            {
                ReportError("No Unity sprite-sheet JSON asset path was provided.");
                return false;
            }

            string normalizedJsonAssetPath = NormalizeAssetPath(jsonAssetPath);
            if (!IsInsideAssets(normalizedJsonAssetPath))
            {
                ReportError("JSON path must be inside Assets/: '" + jsonAssetPath + "'.");
                return false;
            }

            string jsonFullPath = AssetPathToFullPath(normalizedJsonAssetPath);
            if (!File.Exists(jsonFullPath))
            {
                ReportError("Unity sprite-sheet JSON file does not exist: '" + normalizedJsonAssetPath + "'.");
                return false;
            }

            UnitySpriteSheetData sheet;
            try
            {
                string rawJson = File.ReadAllText(jsonFullPath, Encoding.UTF8);
                if (string.IsNullOrWhiteSpace(rawJson))
                {
                    ReportError("Unity sprite-sheet JSON file is empty: '" + normalizedJsonAssetPath + "'.");
                    return false;
                }

                sheet = JsonUtility.FromJson<UnitySpriteSheetData>(rawJson);
            }
            catch (Exception ex)
            {
                ReportError("Failed to parse JSON '" + normalizedJsonAssetPath + "': " + ex.Message);
                return false;
            }

            if (sheet == null)
            {
                ReportError("Failed to deserialize Unity sprite-sheet JSON: '" + normalizedJsonAssetPath + "'.");
                return false;
            }

            if (!string.Equals(sheet.schema, ExpectedSchema, StringComparison.Ordinal))
            {
                string found = string.IsNullOrEmpty(sheet.schema) ? "<missing>" : sheet.schema;
                ReportError(
                    "Unsupported schema in '" + normalizedJsonAssetPath + "': expected '" +
                    ExpectedSchema + "', got '" + found + "'."
                );
                return false;
            }

            if (string.IsNullOrWhiteSpace(sheet.image))
            {
                ReportError("Missing 'image' field in '" + normalizedJsonAssetPath + "'.");
                return false;
            }

            if (sheet.sprites == null || sheet.sprites.Length == 0)
            {
                ReportError("No sprites listed in '" + normalizedJsonAssetPath + "'.");
                return false;
            }

            if (sheet.clips == null || sheet.clips.Length == 0)
            {
                ReportError("No clips listed in '" + normalizedJsonAssetPath + "'.");
                return false;
            }

            string jsonDir = GetAssetDirectory(normalizedJsonAssetPath);
            string pngAssetPath = ResolveRelativeAssetPath(jsonDir, sheet.image);
            if (string.IsNullOrEmpty(pngAssetPath))
            {
                ReportError(
                    "Invalid 'image' path '" + sheet.image + "' in '" + normalizedJsonAssetPath +
                    "'; it must resolve to a file inside Assets/."
                );
                return false;
            }

            string pngFullPath = AssetPathToFullPath(pngAssetPath);
            if (!File.Exists(pngFullPath))
            {
                ReportError(
                    "Missing PNG referenced by '" + normalizedJsonAssetPath + "': expected '" +
                    pngAssetPath + "'."
                );
                return false;
            }

            if (!ValidateSprites(sheet, normalizedJsonAssetPath, out int requiredWidth, out int requiredHeight))
            {
                return false;
            }

            float ppu = ResolvePixelsPerUnit(sheet);
            if (ppu <= 0f || float.IsNaN(ppu) || float.IsInfinity(ppu))
            {
                ReportError("Invalid pixels_per_unit (" + ppu + ") in '" + normalizedJsonAssetPath + "'.");
                return false;
            }

            FilterMode filterMode = ParseFilterMode(sheet.filter_mode, normalizedJsonAssetPath);
            int maxTextureSize = ChooseMaxTextureSize(requiredWidth, requiredHeight);

            TextureImporter importer = GetOrImportTextureImporter(pngAssetPath);
            if (importer == null)
            {
                ReportError("Could not obtain TextureImporter for '" + pngAssetPath + "'.");
                return false;
            }

            // Configure TextureImporter first so SpriteImportMode.Multiple is active before slicing.
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Multiple;
            importer.spritePixelsPerUnit = ppu;
            importer.filterMode = filterMode;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            importer.mipmapEnabled = false;
            importer.alphaIsTransparency = true;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.maxTextureSize = maxTextureSize;
            EditorUtility.SetDirty(importer);
            importer.SaveAndReimport();

            // Re-acquire importer and slice via ISpriteEditorDataProvider while preserving sprite IDs.
            importer = AssetImporter.GetAtPath(pngAssetPath) as TextureImporter;
            if (importer == null)
            {
                ReportError("TextureImporter disappeared after re-import for '" + pngAssetPath + "'.");
                return false;
            }

            if (!SliceWithStableSpriteIds(importer, sheet, pngAssetPath))
            {
                return false;
            }

            Dictionary<string, Sprite> spritesByName = LoadSpritesByName(pngAssetPath);
            if (spritesByName.Count == 0)
            {
                ReportError("No Sprite sub-assets were produced after slicing '" + pngAssetPath + "'.");
                return false;
            }

            if (!CreateOrUpdateAnimationClips(sheet, jsonDir, pngAssetPath, spritesByName, out int createdCount, out int updatedCount))
            {
                return false;
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            Debug.Log(
                "[AgentSpriteForge] Imported '" + (string.IsNullOrEmpty(sheet.name) ? pngAssetPath : sheet.name) +
                "' from '" + normalizedJsonAssetPath + "': " + sheet.sprites.Length + " sprite(s), " +
                createdCount + " AnimationClip(s) created, " + updatedCount + " updated."
            );
            return true;
        }

        private static bool ValidateSprites(
            UnitySpriteSheetData sheet,
            string jsonAssetPath,
            out int requiredWidth,
            out int requiredHeight)
        {
            requiredWidth = 0;
            requiredHeight = 0;

            if (sheet.atlas_size != null && sheet.atlas_size.Length >= 2)
            {
                requiredWidth = Math.Max(requiredWidth, sheet.atlas_size[0]);
                requiredHeight = Math.Max(requiredHeight, sheet.atlas_size[1]);
            }

            var seenNames = new HashSet<string>(StringComparer.Ordinal);
            for (int i = 0; i < sheet.sprites.Length; i++)
            {
                UnitySpriteData s = sheet.sprites[i];
                if (s == null || string.IsNullOrEmpty(s.name))
                {
                    ReportError("Sprite entry " + i + " in '" + jsonAssetPath + "' is missing a name.");
                    return false;
                }

                if (!seenNames.Add(s.name))
                {
                    ReportError("Duplicate sprite name '" + s.name + "' in '" + jsonAssetPath + "'.");
                    return false;
                }

                if (s.rect == null || s.rect.w <= 0 || s.rect.h <= 0 || s.rect.x < 0 || s.rect.y < 0)
                {
                    ReportError("Sprite '" + s.name + "' in '" + jsonAssetPath + "' has an invalid rect.");
                    return false;
                }

                requiredWidth = Math.Max(requiredWidth, s.rect.x + s.rect.w);
                requiredHeight = Math.Max(requiredHeight, s.rect.y + s.rect.h);
            }

            if (requiredWidth <= 0 || requiredHeight <= 0)
            {
                ReportError("Atlas dimensions are not positive in '" + jsonAssetPath + "'.");
                return false;
            }

            return true;
        }

        private static bool SliceWithStableSpriteIds(
            TextureImporter importer,
            UnitySpriteSheetData sheet,
            string pngAssetPath)
        {
            var factory = new SpriteDataProviderFactories();
            factory.Init();
            ISpriteEditorDataProvider dataProvider = factory.GetSpriteEditorDataProviderFromObject(importer);
            if (dataProvider == null)
            {
                ReportError(
                    "Could not initialize ISpriteEditorDataProvider for '" + pngAssetPath + "'. " +
                    "Ensure Unity's 2D Sprite package (com.unity.2d.sprite) is installed."
                );
                return false;
            }

            dataProvider.InitSpriteEditorDataProvider();

            var existingIds = new Dictionary<string, GUID>(StringComparer.Ordinal);
            var existingBorders = new Dictionary<string, Vector4>(StringComparer.Ordinal);
            SpriteRect[] existingRects = dataProvider.GetSpriteRects();
            if (existingRects != null)
            {
                for (int i = 0; i < existingRects.Length; i++)
                {
                    SpriteRect existing = existingRects[i];
                    if (existing == null || string.IsNullOrEmpty(existing.name))
                    {
                        continue;
                    }

                    if (!existing.spriteID.Empty() && !existingIds.ContainsKey(existing.name))
                    {
                        existingIds[existing.name] = existing.spriteID;
                    }

                    existingBorders[existing.name] = existing.border;
                }
            }

            var existingPairsByName = new Dictionary<string, SpriteNameFileIdPair>(StringComparer.Ordinal);
            var nameFileIdProvider = dataProvider.GetDataProvider<ISpriteNameFileIdDataProvider>();
            if (nameFileIdProvider != null)
            {
                IEnumerable<SpriteNameFileIdPair> pairs = nameFileIdProvider.GetNameFileIdPairs();
                if (pairs != null)
                {
                    foreach (SpriteNameFileIdPair pair in pairs)
                    {
                        if (pair == null || string.IsNullOrEmpty(pair.name))
                        {
                            continue;
                        }

                        existingPairsByName[pair.name] = pair;
                        GUID id = pair.GetFileGUID();
                        if (!id.Empty() && !existingIds.ContainsKey(pair.name))
                        {
                            existingIds[pair.name] = id;
                        }
                    }
                }
            }

            Vector2 defaultPivot = ResolvePivot(sheet.pivot, new Vector2(0.5f, 0.5f));
            var newRects = new SpriteRect[sheet.sprites.Length];

            for (int i = 0; i < sheet.sprites.Length; i++)
            {
                UnitySpriteData spriteData = sheet.sprites[i];
                GUID spriteId;
                if (!existingIds.TryGetValue(spriteData.name, out spriteId) || spriteId.Empty())
                {
                    spriteId = CreateDeterministicGuid(sheet.name, spriteData.name);
                }

                Vector2 pivot = ResolvePivot(spriteData.pivot, defaultPivot);
                Vector4 border = existingBorders.TryGetValue(spriteData.name, out Vector4 prevBorder)
                    ? prevBorder
                    : Vector4.zero;

                newRects[i] = new SpriteRect
                {
                    name = spriteData.name,
                    rect = new Rect(spriteData.rect.x, spriteData.rect.y, spriteData.rect.w, spriteData.rect.h),
                    alignment = SpriteAlignment.Custom,
                    pivot = pivot,
                    border = border,
                    spriteID = spriteId
                };

                existingPairsByName[spriteData.name] = new SpriteNameFileIdPair(spriteData.name, spriteId);
            }

            dataProvider.SetSpriteRects(newRects);
            if (nameFileIdProvider != null)
            {
                nameFileIdProvider.SetNameFileIdPairs(existingPairsByName.Values);
            }

            dataProvider.Apply();

            var targetImporter = dataProvider.targetObject as AssetImporter;
            if (targetImporter != null)
            {
                targetImporter.SaveAndReimport();
            }
            else
            {
                importer.SaveAndReimport();
            }

            return true;
        }

        private static bool CreateOrUpdateAnimationClips(
            UnitySpriteSheetData sheet,
            string outputAssetDir,
            string pngAssetPath,
            Dictionary<string, Sprite> spritesByName,
            out int createdCount,
            out int updatedCount)
        {
            createdCount = 0;
            updatedCount = 0;

            EditorCurveBinding spriteBinding = EditorCurveBinding.PPtrCurve(
                string.Empty,
                typeof(SpriteRenderer),
                "m_Sprite"
            );

            string sheetPrefix = SanitizeFileName(sheet.name);
            var usedClipFiles = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            for (int c = 0; c < sheet.clips.Length; c++)
            {
                UnityClipData clipData = sheet.clips[c];
                if (clipData == null || string.IsNullOrWhiteSpace(clipData.name))
                {
                    ReportError("Clip entry " + c + " is missing a name.");
                    return false;
                }

                if (clipData.frames == null || clipData.frames.Length == 0)
                {
                    ReportError("Clip '" + clipData.name + "' has no frames.");
                    return false;
                }

                var keyframes = new List<ObjectReferenceKeyframe>(clipData.frames.Length + 1);
                long elapsedMs = 0;
                Sprite lastSprite = null;

                for (int f = 0; f < clipData.frames.Length; f++)
                {
                    UnityClipFrameData frameData = clipData.frames[f];
                    if (frameData == null || string.IsNullOrEmpty(frameData.sprite))
                    {
                        ReportError("Clip '" + clipData.name + "' frame " + f + " is missing a sprite name.");
                        return false;
                    }

                    if (frameData.duration_ms <= 0)
                    {
                        ReportError(
                            "Clip '" + clipData.name + "' frame " + f + " ('" + frameData.sprite +
                            "') has non-positive duration_ms (" + frameData.duration_ms + ")."
                        );
                        return false;
                    }

                    if (!spritesByName.TryGetValue(frameData.sprite, out Sprite sprite) || sprite == null)
                    {
                        ReportError(
                            "Clip '" + clipData.name + "' frame " + f + " references sprite '" +
                            frameData.sprite + "', which was not found on '" + pngAssetPath + "'."
                        );
                        return false;
                    }

                    keyframes.Add(new ObjectReferenceKeyframe
                    {
                        time = elapsedMs / 1000f,
                        value = sprite
                    });

                    elapsedMs += frameData.duration_ms;
                    lastSprite = sprite;
                }

                // Unity ends a clip one sample after its last keyframe, so repeat the last sprite one sample
                // before the total duration to hold it for its full duration_ms.
                float closingTime = elapsedMs / 1000f - 1f / DefaultFrameRate;
                if (closingTime > keyframes[keyframes.Count - 1].time)
                {
                    keyframes.Add(new ObjectReferenceKeyframe { time = closingTime, value = lastSprite });
                }

                string clipSlug = SanitizeFileName(clipData.name);
                if (string.IsNullOrEmpty(clipSlug))
                {
                    clipSlug = "clip_" + c;
                }

                string baseFileName = string.IsNullOrEmpty(sheetPrefix) ? clipSlug : (sheetPrefix + "_" + clipSlug);
                string uniqueFileName = MakeUniqueName(baseFileName, usedClipFiles);
                string clipAssetPath = CombineAssetPath(outputAssetDir, uniqueFileName + ".anim");

                AnimationClip clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(clipAssetPath);
                bool isNew = clip == null;
                if (isNew)
                {
                    clip = new AnimationClip();
                }
                else
                {
                    clip.ClearCurves();
                }

                clip.frameRate = DefaultFrameRate;
                AnimationUtility.SetObjectReferenceCurve(clip, spriteBinding, keyframes.ToArray());

                AnimationClipSettings settings = AnimationUtility.GetAnimationClipSettings(clip);
                settings.loopTime = clipData.loop;
                AnimationUtility.SetAnimationClipSettings(clip, settings);
                clip.wrapMode = clipData.loop ? WrapMode.Loop : WrapMode.Once;

                if (isNew)
                {
                    AssetDatabase.CreateAsset(clip, clipAssetPath);
                    createdCount++;
                }
                else
                {
                    EditorUtility.SetDirty(clip);
                    updatedCount++;
                }
            }

            return true;
        }

        private static TextureImporter GetOrImportTextureImporter(string pngAssetPath)
        {
            var importer = AssetImporter.GetAtPath(pngAssetPath) as TextureImporter;
            if (importer == null)
            {
                AssetDatabase.ImportAsset(pngAssetPath, ImportAssetOptions.ForceSynchronousImport);
                importer = AssetImporter.GetAtPath(pngAssetPath) as TextureImporter;
            }

            return importer;
        }

        private static Dictionary<string, Sprite> LoadSpritesByName(string pngAssetPath)
        {
            var spritesByName = new Dictionary<string, Sprite>(StringComparer.Ordinal);
            UnityEngine.Object[] assets = AssetDatabase.LoadAllAssetsAtPath(pngAssetPath);
            if (assets == null)
            {
                return spritesByName;
            }

            for (int i = 0; i < assets.Length; i++)
            {
                if (assets[i] is Sprite sprite)
                {
                    spritesByName[sprite.name] = sprite;
                }
            }

            return spritesByName;
        }

        private static float ResolvePixelsPerUnit(UnitySpriteSheetData sheet)
        {
            if (sheet.pixels_per_unit > 0f)
            {
                return sheet.pixels_per_unit;
            }

            if (sheet.sprites != null && sheet.sprites.Length > 0 && sheet.sprites[0] != null &&
                sheet.sprites[0].pixels_per_unit > 0f)
            {
                return sheet.sprites[0].pixels_per_unit;
            }

            return 0f;
        }

        private static Vector2 ResolvePivot(float[] pivotValues, Vector2 fallback)
        {
            if (pivotValues != null && pivotValues.Length >= 2 &&
                !float.IsNaN(pivotValues[0]) && !float.IsInfinity(pivotValues[0]) &&
                !float.IsNaN(pivotValues[1]) && !float.IsInfinity(pivotValues[1]))
            {
                return new Vector2(pivotValues[0], pivotValues[1]);
            }

            return fallback;
        }

        private static FilterMode ParseFilterMode(string filterMode, string jsonAssetPath)
        {
            if (string.Equals(filterMode, "Point", StringComparison.OrdinalIgnoreCase))
            {
                return FilterMode.Point;
            }

            if (string.IsNullOrEmpty(filterMode) ||
                string.Equals(filterMode, "Bilinear", StringComparison.OrdinalIgnoreCase))
            {
                return FilterMode.Bilinear;
            }

            Debug.LogWarning(
                "[AgentSpriteForge] Unknown filter_mode '" + filterMode + "' in '" + jsonAssetPath +
                "'; defaulting to Bilinear."
            );
            return FilterMode.Bilinear;
        }

        private static int ChooseMaxTextureSize(int width, int height)
        {
            int required = Mathf.Max(width, height);
            for (int i = 0; i < ValidMaxTextureSizes.Length; i++)
            {
                if (ValidMaxTextureSizes[i] >= required)
                {
                    return ValidMaxTextureSizes[i];
                }
            }

            return ValidMaxTextureSizes[ValidMaxTextureSizes.Length - 1];
        }

        private static GUID CreateDeterministicGuid(string sheetName, string spriteName)
        {
            string seed = (sheetName ?? string.Empty) + ":" + (spriteName ?? string.Empty);
            using (SHA256 sha = SHA256.Create())
            {
                byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(seed));
                var hex = new StringBuilder(32);
                for (int i = 0; i < 16; i++)
                {
                    hex.Append(hash[i].ToString("x2"));
                }

                var guid = new GUID(hex.ToString());
                return guid.Empty() ? GUID.Generate() : guid;
            }
        }

        private static string GetSelectedJsonAssetPath()
        {
            if (Selection.activeObject == null)
            {
                return null;
            }

            string assetPath = AssetDatabase.GetAssetPath(Selection.activeObject);
            if (string.IsNullOrEmpty(assetPath) || !IsInsideAssets(NormalizeAssetPath(assetPath)))
            {
                return null;
            }

            return assetPath.EndsWith(".json", StringComparison.OrdinalIgnoreCase) ? NormalizeAssetPath(assetPath) : null;
        }

        private static string GetSelectedFolderFullPath()
        {
            if (Selection.activeObject == null)
            {
                return null;
            }

            string assetPath = NormalizeAssetPath(AssetDatabase.GetAssetPath(Selection.activeObject));
            if (string.IsNullOrEmpty(assetPath) || !IsInsideAssets(assetPath))
            {
                return null;
            }

            string fullPath = AssetPathToFullPath(assetPath);
            if (Directory.Exists(fullPath))
            {
                return fullPath;
            }

            string parent = Path.GetDirectoryName(fullPath);
            return !string.IsNullOrEmpty(parent) && Directory.Exists(parent) ? parent : null;
        }

        private static string NormalizeAssetPath(string path)
        {
            return string.IsNullOrEmpty(path) ? string.Empty : path.Replace('\\', '/');
        }

        private static bool IsInsideAssets(string assetPath)
        {
            return string.Equals(assetPath, "Assets", StringComparison.OrdinalIgnoreCase) ||
                   assetPath.StartsWith("Assets/", StringComparison.OrdinalIgnoreCase);
        }

        private static string GetAssetDirectory(string assetPath)
        {
            int slash = assetPath.LastIndexOf('/');
            return slash > 0 ? assetPath.Substring(0, slash) : "Assets";
        }

        private static string CombineAssetPath(string dir, string child)
        {
            string normalizedDir = NormalizeAssetPath(dir).TrimEnd('/');
            string normalizedChild = NormalizeAssetPath(child).TrimStart('/');
            return normalizedDir + "/" + normalizedChild;
        }

        private static string ResolveRelativeAssetPath(string baseAssetDir, string relativePath)
        {
            string normalized = NormalizeAssetPath(relativePath);
            if (string.IsNullOrEmpty(normalized) || normalized.StartsWith("/") || normalized.Contains(":"))
            {
                return null;
            }

            string baseFull = AssetPathToFullPath(baseAssetDir);
            string combinedFull = Path.GetFullPath(Path.Combine(baseFull, normalized));
            return FullPathToAssetPath(combinedFull);
        }

        private static string AssetPathToFullPath(string assetPath)
        {
            string normalized = NormalizeAssetPath(assetPath);
            string assetsRoot = Path.GetFullPath(Application.dataPath);
            if (string.Equals(normalized, "Assets", StringComparison.OrdinalIgnoreCase))
            {
                return assetsRoot;
            }

            string relative = normalized.Substring("Assets/".Length);
            return Path.GetFullPath(Path.Combine(assetsRoot, relative));
        }

        private static string FullPathToAssetPath(string fullPath)
        {
            string normalizedFull = Path.GetFullPath(fullPath).Replace('\\', '/');
            string normalizedAssets = Path.GetFullPath(Application.dataPath).Replace('\\', '/').TrimEnd('/');

            if (string.Equals(normalizedFull, normalizedAssets, StringComparison.OrdinalIgnoreCase))
            {
                return "Assets";
            }

            string prefix = normalizedAssets + "/";
            if (!normalizedFull.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
            {
                return null;
            }

            return "Assets/" + normalizedFull.Substring(prefix.Length);
        }

        private static string SanitizeFileName(string raw)
        {
            if (string.IsNullOrWhiteSpace(raw))
            {
                return string.Empty;
            }

            char[] invalid = Path.GetInvalidFileNameChars();
            var builder = new StringBuilder(raw.Length);
            for (int i = 0; i < raw.Length; i++)
            {
                char ch = raw[i];
                bool bad = ch == '/' || ch == '\\' || ch == ':' || Array.IndexOf(invalid, ch) >= 0;
                builder.Append(bad ? '_' : ch);
            }

            return builder.ToString().Trim();
        }

        private static string MakeUniqueName(string baseName, HashSet<string> used)
        {
            if (used.Add(baseName))
            {
                return baseName;
            }

            int suffix = 2;
            while (!used.Add(baseName + "_" + suffix))
            {
                suffix++;
            }

            return baseName + "_" + suffix;
        }

        private static void ReportError(string message)
        {
            Debug.LogError("[AgentSpriteForge] " + message);
            if (!Application.isBatchMode)
            {
                EditorUtility.DisplayDialog("Agent Sprite Forge Import Error", message, "OK");
            }
        }
    }
}
#endif
