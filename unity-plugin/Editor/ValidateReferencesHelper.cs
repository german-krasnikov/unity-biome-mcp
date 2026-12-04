using System;
using System.Collections.Generic;
using System.Reflection;
using System.Text;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor;

namespace UnityMCP.Editor
{
    internal static class ValidateReferencesHelper
    {
        [Serializable]
        internal sealed class Report
        {
            public int missing_refs;
            public int errors;
            public string details;
        }

        public static string Validate(string path, int depth, bool ignoreOptional, bool verbose = false)
        {
            // ignoreOptional reserved for future use
            var sb = new StringBuilder();
            int ok = 0, errors = 0, missing = 0;
            if (path == "/")
            {
                foreach (var root in SceneManager.GetActiveScene().GetRootGameObjects())
                    ValidateRecursive(root, depth, sb, ref ok, ref errors, ref missing, verbose, sceneWide: true);
            }
            else
            {
                var go = ComponentSerializer.FindObjectOrThrow(path);
                ValidateRecursive(go, depth, sb, ref ok, ref errors, ref missing, verbose, sceneWide: false);
            }

            if (sb.Length > 0) sb.AppendLine();
            // MISSING refs are unresolvable dangling pointers — count toward error total.
            int totalErrors = errors + missing;
            sb.Append($"{totalErrors} ERROR, {ok} OK");
            if (missing > 0) sb.Append($" ({missing} missing ref(s), {errors} broken script(s))");
            return JsonUtility.ToJson(new Report
            {
                missing_refs = missing,
                errors = totalErrors,
                details = sb.ToString(),
            });
        }

        private static void ValidateRecursive(GameObject go, int depth, StringBuilder sb,
            ref int ok, ref int errors, ref int missing, bool verbose, bool sceneWide)
        {
            const HideFlags temporary = HideFlags.HideInHierarchy | HideFlags.DontSaveInEditor;
            if (sceneWide && (go.hideFlags & temporary) != 0) return;
            ValidateObject(go, sb, ref ok, ref errors, ref missing, verbose);
            if (depth <= 1) return;
            foreach (Transform child in go.transform)
                ValidateRecursive(child.gameObject, depth - 1, sb, ref ok, ref errors, ref missing, verbose, sceneWide);
        }

        private static void ValidateObject(GameObject go, StringBuilder sb,
            ref int ok, ref int errors, ref int missing, bool verbose)
        {
            var goPath = ComponentSerializer.GetPath(go);
            if (PrefabUtility.GetPrefabInstanceStatus(go) == PrefabInstanceStatus.MissingAsset)
            {
                sb.Append("[ERROR] ").Append(goPath).AppendLine(" — missing prefab asset");
                errors++;
                return;
            }
            int localOk = ok, localErrors = errors, localMissing = missing;
            foreach (var comp in go.GetComponents<Component>())
            {
                if (comp == null)
                {
                    sb.Append("[ERROR] ").Append(goPath).AppendLine(" — missing script (null component)");
                    localErrors++;
                    continue;
                }
                if (comp is Transform) continue;

                var so = new SerializedObject(comp);
                var compType = comp.GetType().Name;
                // G4/P-117: Only Mesh (4) render mode requires m_Mesh; all others are billboard-style.
                // Skip m_Mesh for Billboard, Stretch, HorizontalBillboard, VerticalBillboard, None
                // to avoid false MISSING reports on GroundSparks-style particle renderers.
                bool skipMesh = comp is ParticleSystemRenderer psr
                    && psr.renderMode is ParticleSystemRenderMode.Billboard
                                      or ParticleSystemRenderMode.Stretch
                                      or ParticleSystemRenderMode.HorizontalBillboard
                                      or ParticleSystemRenderMode.VerticalBillboard
                                      or ParticleSystemRenderMode.None;
                // G51: Collect fields marked [AllowNull] — intentionally nullable, skip MISSING detection.
                var allowNullFields = GetAllowNullFieldNames(comp.GetType());
                ReferenceHelper.WalkObjectRefs(so, (p, label) =>
                {
                    if (skipMesh && label == "m_Mesh") return;
                    if (allowNullFields.Contains(p.name)) return;
                    CheckRef(p, label, goPath, compType, sb, ref localOk, ref localErrors, ref localMissing, verbose);
                });
            }
            ok = localOk; errors = localErrors; missing = localMissing;
        }

        private static HashSet<string> GetAllowNullFieldNames(Type type)
        {
            var result = new HashSet<string>(StringComparer.Ordinal);
            for (var t = type; t != null && t != typeof(object); t = t.BaseType)
            {
                foreach (var field in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic))
                {
                    if (field.GetCustomAttribute<AllowNullAttribute>() != null)
                        result.Add(field.Name);
                }
            }
            return result;
        }

        private static void CheckRef(SerializedProperty prop, string propName, string goPath,
            string compType, StringBuilder sb, ref int ok, ref int errors, ref int missing, bool verbose)
        {
            var hasObjectId = TransientObjectId.HasSerializedReference(prop);
            var value = prop.objectReferenceValue;

            if (hasObjectId && value == null)
            {
                sb.Append("[MISSING] ").Append(goPath)
                  .Append(" [").Append(compType).Append("].").AppendLine(propName);
                missing++;
            }
            else if (value != null)
            {
                if (verbose)
                {
                    sb.Append("[OK] ").Append(goPath)
                      .Append(" [").Append(compType).Append("].").Append(propName)
                      .Append(": ").AppendLine(value.name);
                }
                ok++;
            }
        }
    }
}
