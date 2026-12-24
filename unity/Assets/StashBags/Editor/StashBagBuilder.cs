// Makes the bag items of this mod from the OBJ models in <repo>\models, then builds them with MeatKit.
//
// Menu (Unity's top bar):
//   StashBoard > Make and build bags   both steps below, one after the other
//   StashBoard > 1. Make bag items       mesh, material, spawner icon, prefab, FVRObject, spawner entry, MeatKit profile
//   StashBoard > 2. Build with MeatKit   MeatKit's build of that profile (out: unity\AssetBundles\<package>\<version>\)
// Batch: Unity.exe -batchmode -projectPath <repo>\unity -executeMethod StashBags.StashBagBuilder.BatchMakeAndBuild -quit
//
// Everything it makes goes to Assets\StashBags\Generated\ (not in git; run it again to remake). A second run keeps the
// assets and their GUIDs and only rewrites their contents.
//
// The item copies the game's own Backpack A (PlayerBackPack_A in the bundle assets_resources_objectids_toytargetstools,
// read on 2026-12-08), without its quickbelt slots (StashBoard keeps what is in the bag):
//   root (layer Interactable): FVRPhysicalObject, a trigger box for the hand, Rigidbody (10 kg, drag 0.25)
//     QBSlotType Backpack, Size Large, Harnessable, not spawn-lockable, free grab (UseGrabPointChild, no grip rotation)
//   Phys (layer Default): the solid box that hits the world
//   Geo: the model
//   _Pose: where the hand holds it when it flies to the hand (grab laser): on the back side, a third of the height up from
//          the bottom (the user, after 0.1.0-a9); Backpack A's rotation turned 180 degrees about the depth axis (with
//          Backpack A's own, the bag came to the hand upside down, 0.1.0-a8)
//   _QBPose: the point that sits on the back slot (the root itself)
// Axes as in Backpack A: +Z is the side against the wearer's back, -Z the outer side (the panel's side, Face "-Z"),
// +Y up. The OBJ files (Fusion, centimeters, Y up) have their flat back at z = 0 and the front at +z.
// Size: 60 % of the OBJ's (the user, 2026-12-08: the models are drawn too big), then each bag's own Scale (width, height,
// depth; the user's numbers after trying 0.1.0-a8).
// What is seen is models\detailed\ (tools/make_models.py: simple angular shapes, in real
// centimeters; 1.0.0-a33), put where the user's own model is. That one still gives the size, the place and the colliders.
// Placement on the back: the slot point (_QBPose, the root) is a quarter of the height below the top (Large bags: a third;
// the user, 2026-12-08), then each bag's own Raise (meters, + is up; the user's numbers after 0.1.0-a10); the back surface
// sits 4 cm behind it (Backpack A: 0.039).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using FistVR;
using MeatKit;
using UnityEditor;
using UnityEngine;

namespace StashBags
{
	public static partial class StashBagBuilder // the test cubes: StashTestCubes.cs
	{
		private class Bag
		{
			public string ItemID, Name, File;
			public float AttachFromTop;  // where the back slot holds it: this part of the height below the top
			public Vector3 Scale;        // width, height, depth, on top of the 60 %
			public float Raise;          // moves the bag up (+) or down (-) on the back, meters
			public float Mass;           // kg (docs/bag_layouts.xlsx, 0.1.0-a19; before, 10 kg each)
			// A pouch (1.0.0-a29): goes into the ordinary quickbelt slots (Medium), not the back slot. The slot holds it by its middle,
			// its outer side forward (_QBPose is turned half around; the bags' -Z side looks away from the wearer's back)
			public bool Pouch;
			// The test cubes: the item's class, and what else it gets (last, before it is saved)
			public Type Component = typeof(FVRPhysicalObject);
			public Action<GameObject, FVRPhysicalObject> Extra;
			// The model that is shown: models\detailed\<File>; a pouch has only its File
			public string Shown { get { return Pouch ? File : "detailed/" + File; } }
			public Bag(string id, string name, string file, float attach, Vector3 scale, float raise, float mass)
			{ ItemID = id; Name = name; File = file; AttachFromTop = attach; Scale = scale; Raise = raise; Mass = mass; }
		}

		// The bags. ItemID must match the *.stashbag.json in package\Bags\ (StashBoard finds the bag by it).
		private static readonly Bag[] Bags =
		{
			new Bag("SB_SmallBag1", "Small bag 1", "Small bag 1.obj", 1f / 4f, new Vector3(1f, 1.1f, 1.5f), 0f, 0.48f),
			new Bag("SB_SmallBag2", "Small bag 2", "Small bag 2.obj", 1f / 4f, new Vector3(1.15f, 1.15f, 1.15f), 0f, 0.984f),
			new Bag("SB_MediumBag1", "Medium bag 1", "Medium bag 1.obj", 1f / 4f, new Vector3(1.25f, 1.5f, 1.25f), -0.05f, 1.0f),
			new Bag("SB_MediumBag2", "Medium bag 2", "Medium bag 2.obj", 1f / 4f, new Vector3(1.1f, 1.5f, 1.5f), -0.05f, 2.0f),
			new Bag("SB_MediumBag3", "Medium bag 3", "Medium bag 3.obj", 1f / 4f, new Vector3(1.1f, 1.7f, 1.6f), 0.05f, 2.8f),
			new Bag("SB_LargeBag1", "Large bag 1", "Large bag 1.obj", 1f / 3f, new Vector3(1.75f, 1.75f, 1.75f), 0f, 3.48f),
			new Bag("SB_LargeBag2", "Large bag 2", "Large bag 2.obj", 1f / 3f, new Vector3(1.6f, 1.85f, 1.7f), 0.10f, 3.5f),
			// Drafts by tools/make_models.py, drawn in real size (so the 60 % is undone)
			new Bag("SB_Pouch", "Pouch", "Pouch.obj", 0.5f, Vector3.one / 0.6f, 0f, 0.6f) { Pouch = true },
			new Bag("SB_AmmoPouch", "Ammo pouch", "Ammo pouch.obj", 0.5f, Vector3.one / 0.6f, 0f, 0.3f) { Pouch = true },
		};

		private const string SampleName = "Stashboard_bagsystem_sample", SampleBundle = "stashboard_bags", SampleRoot = "Assets/StashBags/Generated";
		// What is made now (the sample; the test cubes while StashTestCubes makes them)
		private static string PackageName = SampleName, BundleName = SampleBundle, Root = SampleRoot;
		private static string PackageDir { get { return PackageName == SampleName ? Path.Combine(RepoDir, "package") : Path.Combine(RepoDir, "test_cubes/package"); } }
		private const string Author = "AnNmann_1w2ef";

		private const float Unit = 0.01f * 0.6f; // OBJ centimeters -> meters, at 60 %
		private const float BackZ = 0.04f;       // the back surface, behind the slot point (Backpack A: 0.039)
		private const float PoseFromBottom = 1f / 3f, PoseZ = 0.032f;  // the grab laser's hold point; z as Backpack A's _Pose (0.0319)
		private static readonly Quaternion PoseRot =  // Backpack A's _Pose, turned 180 degrees about the depth axis (Z)
			Quaternion.AngleAxis(180f, Vector3.forward) * new Quaternion(0f, -0.7071068f, 0.7071068f, 0f);
		private static readonly Color Gray = new Color(0.627f, 0.627f, 0.627f, 1f);  // the models' MTL color (Kd)
		private static readonly Color DarkGray = new Color(0.44f, 0.44f, 0.45f, 1f); // some panels and lids (1.0.0-a32)
		private static readonly Color StrapGray = new Color(0.27f, 0.27f, 0.28f, 1f); // straps, buckles, handles (1.0.0-a31)
		private const int Interactable = 10;     // the game's layer for things the hand can grab
		private const int IconLayer = 31;        // only for rendering the spawner icons

		// ---------- menu ----------

		[MenuItem("StashBoard/Make and build bags", priority = 0)]
		public static void MakeAndBuild()
		{
			if (!MakeAll()) return;
			EditorApplication.delayCall += Build;  // after Unity has imported what MakeAll wrote
		}

		[MenuItem("StashBoard/1. Make bag items", priority = 20)]
		public static void MakeOnly()
		{
			if (MakeAll())
				EditorUtility.DisplayDialog("StashBoard bags", Bags.Length + " bags made in " + Root + ".\nNext: StashBoard > 2. Build with MeatKit.", "OK");
		}

		[MenuItem("StashBoard/2. Build with MeatKit", priority = 21)]
		public static void Build()
		{
			BuildProfile profile = AssetDatabase.LoadAssetAtPath<BuildProfile>(Root + "/Build/BagsProfile.asset");
			if (profile == null)
			{
				EditorUtility.DisplayDialog("StashBoard bags", "Make the bag items first (StashBoard > 1. Make bag items).", "OK");
				return;
			}
			SelectProfile(profile);
			global::MeatKit.MeatKit.DoBuild();
			Debug.Log("[StashBags] MeatKit build finished: " + Path.GetFullPath(profile.ExportPath));
		}

		public static void BatchMakeAndBuild()
		{
			if (!MakeAll()) throw new Exception("[StashBags] making the bags failed (see the log above)");
			AssetDatabase.Refresh();
			Build();
		}

		// ---------- making ----------

		private static string RepoDir { get { return Path.GetFullPath(Path.Combine(Application.dataPath, "../..")); } }

		private static bool MakeAll()
		{
			string models = Path.Combine(RepoDir, "models");
			foreach (Bag b in Bags)
				foreach (string file in new[] { b.File, b.Shown })
					if (!File.Exists(Path.Combine(models, file)))
					{
						string text = "Model not found (python -I tools/make_models.py models makes the detailed ones):\n" + Path.Combine(models, file);
						Debug.LogError("[StashBags] " + text);
						EditorUtility.DisplayDialog("StashBoard bags", text, "OK");
						return false;
					}

			Folder(Root); Folder(Root + "/Meshes"); Folder(Root + "/Icons"); Folder(Root + "/Items"); Folder(Root + "/Build");
			Material[] mats = { MakeMaterial("BagGray", Gray), MakeMaterial("BagDark", DarkGray), MakeMaterial("BagStrap", StrapGray) }; // as Model.Tris
			var prefabs = new List<GameObject>();
			var objects = new List<FVRObject>();
			var entries = new List<OtherLoader.ItemSpawnerEntry>();
			Sprite folderIcon = null;
			try
			{
				for (int i = 0; i < Bags.Length; i++)
				{
					Bag b = Bags[i];
					EditorUtility.DisplayProgressBar("StashBoard bags", b.Name, (float)i / Bags.Length);
					Bounds body;
					Mesh mesh = MakeMesh(b, models, out body);
					Sprite icon = MakeIcon(b, mesh, mats);
					if (b.ItemID == FolderIconFrom) folderIcon = icon;
					FVRObject fvr = LoadOrCreate<FVRObject>(Root + "/Items/" + b.ItemID + "_Object.asset");
					GameObject prefab = MakePrefab(b, mesh, body, mats, fvr);
					FillObject(fvr, b, prefab);
					OtherLoader.ItemSpawnerEntry entry = LoadOrCreate<OtherLoader.ItemSpawnerEntry>(Root + "/Items/" + b.ItemID + "_Entry.asset");
					FillEntry(entry, b, icon);
					prefabs.Add(prefab); objects.Add(fvr); entries.Add(entry);
				}
				OtherLoader.ItemSpawnerEntry folder = LoadOrCreate<OtherLoader.ItemSpawnerEntry>(Root + "/Items/SB_Folder_Entry.asset");
				FillFolder(folder, folderIcon);
				entries.Insert(0, folder);
				MakeBuildAssets(prefabs, objects, entries);
			}
			finally { EditorUtility.ClearProgressBar(); }
			AssetDatabase.SaveAssets();
			Debug.Log("[StashBags] made " + Bags.Length + " bags in " + Root);
			return true;
		}

		private static Material MakeMaterial(string name, Color color)
		{
			string path = Root + "/" + name + ".mat";
			Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
			if (m == null) { m = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
			m.shader = Shader.Find("Standard");
			m.color = color;
			m.SetFloat("_Metallic", 0f);
			m.SetFloat("_Glossiness", 0f);
			// No shine at all (MD6): no specular highlight, no reflections.
			m.SetFloat("_SpecularHighlights", 0f); m.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");
			m.SetFloat("_GlossyReflections", 0f); m.EnableKeyword("_GLOSSYREFLECTIONS_OFF");
			EditorUtility.SetDirty(m);
			return m;
		}

		/// <summary>An OBJ in the item's axes, not placed yet.</summary>
		private class Model
		{
			public List<Vector3> Verts = new List<Vector3>(), Norms = new List<Vector3>();
			public List<int>[] Tris = { new List<int>(), new List<int>(), new List<int>() }; // the cloth; "usemtl Dark"; "usemtl Strap"
			public bool HaveNormals;
			public Bounds Bounds;
		}

		// Reads the OBJ (v / vn / f, polygons as fans; see the top of the file).
		private static Model ReadModel(string file, Vector3 k3)
		{
			var model = new Model();
			var pos = new List<Vector3>(); var nrm = new List<Vector3>();
			List<Vector3> verts = model.Verts, norms = model.Norms;
			List<int> tris = model.Tris[0];
			var seen = new Dictionary<string, int>();
			foreach (string raw in File.ReadAllLines(file))
			{
				string line = raw.Trim();
				string[] p = line.Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
				if (p.Length == 0) continue;
				if (p[0] == "v") pos.Add(new Vector3(F(p[1]), F(p[2]), F(p[3])));
				else if (p[0] == "vn") nrm.Add(new Vector3(F(p[1]), F(p[2]), F(p[3])));
				else if (p[0] == "usemtl") tris = model.Tris[p.Length < 2 ? 0 : p[1] == "Strap" ? 2 : p[1] == "Dark" ? 1 : 0];
				else if (p[0] == "f")
				{
					var face = new List<int>();
					for (int k = 1; k < p.Length; k++)
					{
						int idx;
						if (!seen.TryGetValue(p[k], out idx))
						{
							string[] s = p[k].Split('/');
							int vi = Index(s[0], pos.Count);
							int ni = s.Length > 2 && s[2].Length > 0 ? Index(s[2], nrm.Count) : -1;
							Vector3 v = pos[vi];
							verts.Add(new Vector3(v.x * Unit * k3.x, v.y * Unit * k3.y, -v.z * Unit * k3.z));  // mirror z: OBJ is right-handed
							Vector3 n = ni >= 0 ? nrm[ni] : Vector3.zero;
							norms.Add(new Vector3(n.x / k3.x, n.y / k3.y, -n.z / k3.z).normalized);  // normals of a stretched shape
							idx = verts.Count - 1;
							seen[p[k]] = idx;
						}
						face.Add(idx);
					}
					for (int k = 1; k + 1 < face.Count; k++)
					{
						// the mirror turns the faces inside out, so the order is reversed
						tris.Add(face[0]); tris.Add(face[k + 1]); tris.Add(face[k]);
					}
				}
			}
			if (verts.Count == 0) throw new Exception("[StashBags] no vertices in " + file);
			model.HaveNormals = nrm.Count > 0;
			model.Bounds = new Bounds(verts[0], Vector3.zero);
			foreach (Vector3 v in verts) model.Bounds.Encapsulate(v);
			return model;
		}

		/// <summary>The mesh that is shown; body: the user's own model's box, where the item has it (its size and colliders).</summary>
		private static Mesh MakeMesh(Bag b, string models, out Bounds body)
		{
			Bounds bb = ReadModel(Path.Combine(models, b.File), b.Scale).Bounds;
			Model model = ReadModel(Path.Combine(models, b.Shown), b.Pouch ? b.Scale : Vector3.one / 0.6f);
			List<Vector3> verts = model.Verts;

			// Place it: back surface (OBJ z = 0, now the largest z) at +BackZ, the slot point AttachFromTop of the height
			// below the top, centered left-right.
			Vector3 shift = new Vector3(-bb.center.x, b.AttachFromTop * bb.size.y - bb.max.y + b.Raise, BackZ - bb.max.z);
			for (int i = 0; i < verts.Count; i++) verts[i] += shift;
			body = new Bounds(bb.center + shift, bb.size);

			string path = Root + "/Meshes/" + b.ItemID + ".asset";
			Mesh mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
			if (mesh == null) { mesh = new Mesh(); AssetDatabase.CreateAsset(mesh, path); }
			mesh.Clear();
			mesh.name = b.ItemID;
			mesh.SetVertices(verts);
			mesh.subMeshCount = model.Tris.Length;
			for (int i = 0; i < model.Tris.Length; i++) mesh.SetTriangles(model.Tris[i], i);
			if (model.HaveNormals) mesh.SetNormals(model.Norms); else mesh.RecalculateNormals();
			mesh.RecalculateBounds();
			EditorUtility.SetDirty(mesh);
			return mesh;
		}

		private static float F(string s) { return float.Parse(s, NumberStyles.Float, CultureInfo.InvariantCulture); }

		private static int Index(string s, int count)
		{
			int i = int.Parse(s, CultureInfo.InvariantCulture);
			return i < 0 ? count + i : i - 1;
		}

		private static GameObject MakePrefab(Bag b, Mesh mesh, Bounds bb, Material[] mats, FVRObject fvr)
		{
			var root = new GameObject(b.ItemID);
			try
			{
				root.layer = Interactable;

				var geo = new GameObject("Geo");
				geo.transform.SetParent(root.transform, false);
				geo.AddComponent<MeshFilter>().sharedMesh = mesh;
				geo.AddComponent<MeshRenderer>().sharedMaterials = mats;

				var phys = new GameObject("Phys");
				phys.transform.SetParent(root.transform, false);
				BoxCollider solid = phys.AddComponent<BoxCollider>();
				solid.center = bb.center; solid.size = bb.size;

				Transform pose = new GameObject("_Pose").transform;
				pose.SetParent(root.transform, false);
				pose.localPosition = new Vector3(0f, bb.min.y + PoseFromBottom * bb.size.y, PoseZ);
				pose.localRotation = PoseRot;
				Transform qbPose = new GameObject("_QBPose").transform;
				qbPose.SetParent(root.transform, false);
				if (b.Pouch)
				{
					qbPose.localPosition = bb.center;
					qbPose.localRotation = Quaternion.AngleAxis(180f, Vector3.up);
				}

				BoxCollider hand = root.AddComponent<BoxCollider>();
				hand.isTrigger = true; hand.center = bb.center; hand.size = bb.size;

				Rigidbody rb = root.AddComponent<Rigidbody>();
				rb.mass = b.Mass; rb.drag = 0.25f; rb.angularDrag = 0.05f; rb.useGravity = true;

				FVRPhysicalObject o = (FVRPhysicalObject)root.AddComponent(b.Component);
				o.ControlType = 0;
				o.PoseOverride = pose;
				o.QBPoseOverride = qbPose;
				o.UseGrabPointChild = true;
				o.UseGripRotInterp = false;
				o.PositionInterpSpeed = 1f;
				o.RotationInterpSpeed = 1f;
				o.EndInteractionIfDistant = true;
				o.EndInteractionDistance = 0.35f;
				o.ObjectWrapper = fvr;
				o.SpawnLockable = false;
				o.Harnessable = true;
				o.HandlingReleaseIntoSlotSound = HandlingReleaseIntoSlotType.Generic;
				o.Size = b.Pouch ? FVRPhysicalObject.FVRPhysicalObjectSize.Medium : FVRPhysicalObject.FVRPhysicalObjectSize.Large;
				o.QBSlotType = b.Pouch ? FVRQuickBeltSlot.QuickbeltSlotType.Standard : FVRQuickBeltSlot.QuickbeltSlotType.Backpack;
				o.DoesReleaseOverrideVelocity = true;
				o.DoesReleaseAddVelocity = false;
				o.ThrowVelMultiplier = 1f;
				o.ThrowAngMultiplier = 1f;
				o.MoveIntensity = 1f;
				o.RotIntensity = 1f;
				o.UsesGravity = true;
				o.DistantGrabbable = true;
				o.Slots = new FVRQuickBeltSlot[0];
				if (b.Extra != null) b.Extra(root, o);

				string path = Root + "/Items/" + b.ItemID + ".prefab";
				GameObject existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
				return existing != null
					? PrefabUtility.ReplacePrefab(root, existing, ReplacePrefabOptions.ReplaceNameBased)
					: PrefabUtility.CreatePrefab(path, root);
			}
			finally { UnityEngine.Object.DestroyImmediate(root); }
		}

		private static void FillObject(FVRObject o, Bag b, GameObject prefab)
		{
			o.ItemID = b.ItemID;
			o.DisplayName = b.Name;
			o.Category = FVRObject.ObjectCategory.Backpack;
			o.Mass = b.Mass; // as the rigidbody (shown by the game's lists)
			o.SpawnedFromId = b.ItemID;
			o.MinCapacityRelated = -1;
			o.MaxCapacityRelated = -1;
			o.OSple = true;
			EditorUtility.SetDirty(o);
			// AnvilAsset's prefab reference: the prefab's asset path; OtherLoader fills in the bundle when it loads.
			var so = new SerializedObject(o);
			SetString(so, "m_anvilPrefab.Guid", "");
			SetString(so, "m_anvilPrefab.Bundle", "");
			SetString(so, "m_anvilPrefab.AssetName", AssetDatabase.GetAssetPath(prefab));
			SerializedProperty export = so.FindProperty("m_export");
			if (export != null) export.boolValue = true;
			so.ApplyModifiedPropertiesWithoutUndo();
		}

		private static void SetString(SerializedObject so, string path, string value)
		{
			SerializedProperty p = so.FindProperty(path);
			if (p == null) throw new Exception("[StashBags] FVRObject has no " + path);
			p.stringValue = value;
		}

		// The item spawner's folder for these bags (the user, 1.0.0-a38). OtherLoaderPatched (2.5.3) shows it under MODDED CATEGORIES,
		// and no longer lists the bags under Tools/Toys > Backpack; the original OtherLoader shows it in that list.
		private const string FolderPath = "ToolsToys/Backpack/StashBoardBags", FolderIconFrom = "SB_LargeBag2";

		private static void FillFolder(OtherLoader.ItemSpawnerEntry e, Sprite icon)
		{
			e.MainObjectID = "";                             // no item: a folder
			e.MainObjectObj = null;
			e.SpawnWithIDs = new List<string>();
			e.SecondaryObjectIDs = new List<string>();
			e.SpawnWithObjs = new List<FVRObject>();
			e.SecondaryObjs = new List<FVRObject>();
			e.EntryPath = FolderPath;
			e.Page = ItemSpawnerV2.PageMode.ToolsToys;
			e.SubCategory = ItemSpawnerID.ESubCategory.Backpack;
			e.EntryIcon = icon;
			e.DisplayName = "StashBoard bags";
			e.IsDisplayedInMainEntry = true;
			e.ModTags = new List<string>();
			e.TutorialBlockIDs = new List<string>();
			e.IsReward = false;
			e.IsModded = false;
			EditorUtility.SetDirty(e);
		}

		private static void FillEntry(OtherLoader.ItemSpawnerEntry e, Bag b, Sprite icon)
		{
			e.MainObjectID = b.ItemID;
			e.SpawnWithIDs = new List<string>();
			e.SecondaryObjectIDs = new List<string>();
			e.SpawnWithObjs = new List<FVRObject>();
			e.SecondaryObjs = new List<FVRObject>();
			e.EntryPath = FolderPath + "/" + b.ItemID;
			e.Page = ItemSpawnerV2.PageMode.ToolsToys;
			e.SubCategory = ItemSpawnerID.ESubCategory.Backpack;
			e.EntryIcon = icon;
			e.DisplayName = b.Name;
			e.IsDisplayedInMainEntry = true;
			e.ModTags = new List<string> { "StashBoard" };
			e.TutorialBlockIDs = new List<string>();
			e.UsesLargeSpawnPad = true;
			e.IsReward = false;
			e.IsModded = false;
			EditorUtility.SetDirty(e);
		}

		// ---------- spawner icon ----------

		private static Sprite MakeIcon(Bag b, Mesh mesh, Material[] mats)
		{
			const int size = 256;
			var made = new List<UnityEngine.Object>();
			RenderTexture rt = null;
			RenderTexture before = RenderTexture.active;
			try
			{
				var go = new GameObject("icon model"); made.Add(go);
				go.hideFlags = HideFlags.HideAndDontSave; go.layer = IconLayer;
				go.transform.position = new Vector3(0f, -1000f, 0f);
				go.AddComponent<MeshFilter>().sharedMesh = mesh;
				go.AddComponent<MeshRenderer>().sharedMaterials = mats;
				Vector3 c = go.transform.TransformPoint(mesh.bounds.center);
				float r = mesh.bounds.extents.magnitude;

				Light key = MakeLight(made, new Vector3(30f, 25f, 0f), 1.0f);
				Light fill = MakeLight(made, new Vector3(10f, -55f, 0f), 0.5f);

				var camGo = new GameObject("icon camera"); made.Add(camGo);
				camGo.hideFlags = HideFlags.HideAndDontSave;
				Camera cam = camGo.AddComponent<Camera>();
				cam.enabled = false;
				cam.cullingMask = 1 << IconLayer;
				cam.clearFlags = CameraClearFlags.SolidColor;
				cam.backgroundColor = new Color(0.16f, 0.17f, 0.19f, 1f);
				cam.fieldOfView = 25f;
				// From the outer side (-Z), a little from above and to the left.
				Vector3 dir = Quaternion.Euler(18f, 30f, 0f) * Vector3.forward;
				float dist = r / Mathf.Sin(cam.fieldOfView * 0.5f * Mathf.Deg2Rad) * 1.05f;
				cam.transform.position = c - dir * dist;
				cam.transform.rotation = Quaternion.LookRotation(dir);
				cam.nearClipPlane = 0.01f; cam.farClipPlane = dist * 3f;

				rt = new RenderTexture(size, size, 24, RenderTextureFormat.ARGB32);
				rt.antiAliasing = 8;
				cam.targetTexture = rt;
				cam.Render();
				RenderTexture.active = rt;
				var tex = new Texture2D(size, size, TextureFormat.RGB24, false);
				tex.ReadPixels(new Rect(0, 0, size, size), 0, 0);
				tex.Apply();
				made.Add(tex);
				cam.targetTexture = null;
				key.enabled = false; fill.enabled = false;

				string path = Root + "/Icons/" + b.ItemID + ".png";
				File.WriteAllBytes(Path.GetFullPath(path), tex.EncodeToPNG());
				AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
				var ti = (TextureImporter)AssetImporter.GetAtPath(path);
				ti.textureType = TextureImporterType.Sprite;
				ti.spriteImportMode = SpriteImportMode.Single;
				ti.mipmapEnabled = false;
				ti.textureCompression = TextureImporterCompression.Uncompressed;
				ti.SaveAndReimport();
				return AssetDatabase.LoadAssetAtPath<Sprite>(path);
			}
			finally
			{
				RenderTexture.active = before;
				foreach (UnityEngine.Object o in made) if (o != null) UnityEngine.Object.DestroyImmediate(o);
				if (rt != null) { rt.Release(); UnityEngine.Object.DestroyImmediate(rt); }
			}
		}

		private static Light MakeLight(List<UnityEngine.Object> made, Vector3 euler, float intensity)
		{
			var go = new GameObject("icon light"); made.Add(go);
			go.hideFlags = HideFlags.HideAndDontSave;
			go.transform.rotation = Quaternion.Euler(euler);
			Light l = go.AddComponent<Light>();
			l.type = LightType.Directional;
			l.intensity = intensity;
			l.cullingMask = 1 << IconLayer;
			l.shadows = LightShadows.None;
			return l;
		}

		// ---------- MeatKit ----------

		private static void MakeBuildAssets(List<GameObject> prefabs, List<FVRObject> objects, List<OtherLoader.ItemSpawnerEntry> entries)
		{
			string dir = Root + "/Build";
			string pkg = PackageDir;

			// MeatKit wants an icon and a readme of its own; tools\pack.ps1 makes the real package from package\.
			CopyIn(Path.Combine(pkg, "icon.png"), dir + "/icon.png");
			CopyIn(Path.Combine(pkg, "README.md"), dir + "/README.md");

			OtherLoaderBuildItem item = LoadOrCreate<OtherLoaderBuildItem>(dir + "/BagsItem.asset");
			item.BundleName = BundleName;
			item.Prefabs = prefabs;
			item.SpawnerEntries = entries;
			item.FVRObjects = objects;
			item.AccuracyCharts = new List<FVRFireArmMechanicalAccuracyChart>();
			item.RoundData = new List<FVRFireArmRoundDisplayData>();
			item.HandlingGrabSets = new List<HandlingGrabSet>();
			item.HandlingReleaseSets = new List<HandlingReleaseSet>();
			item.HandlingReleaseSlotSets = new List<HandlingReleaseIntoSlotSet>();
			item.AudioBulletImpactSets = new List<AudioBulletImpactSet>();
			item.AudioImpactSets = new List<AudioImpactSet>();
			item.TutorialBlocks = new List<TutorialBlock>();
			item.TutorialVideos = new List<UnityEngine.Object>();
			item.OnDemand = true;
			EditorUtility.SetDirty(item);

			OtherLoaderBuildRoot root = LoadOrCreate<OtherLoaderBuildRoot>(dir + "/BagsRoot.asset");
			root.BuildItemsFirst = new List<OtherLoaderBuildItem>();
			root.BuildItemsAny = new List<OtherLoaderBuildItem> { item };
			root.BuildItemsLast = new List<OtherLoaderBuildItem>();
			root.LoadDependancies = new List<string>();
			root.BepinexDependancies = new List<BepinexDepPair>();
			root.SelfLoading = true;
			EditorUtility.SetDirty(root);

			BuildProfile p = LoadOrCreate<BuildProfile>(dir + "/BagsProfile.asset");
			p.PackageName = PackageName;
			p.Author = Author;
			p.Version = PackageVersion(Path.Combine(pkg, "manifest.json"));
			p.Icon = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/icon.png");
			p.ReadMe = AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(dir + "/README.md");
			p.Changelog = null;
			p.WebsiteURL = "https://github.com/anman1w2ef/Stashboard_bagsystem_sample";
			p.Description = PackageName == SampleName ? "Bags for StashBoard." : "Test cubes for StashBoard.";
			p.AdditionalDependencies = new string[0];
			p.StripNamespaces = true;
			p.AdditionalNamespaces = new string[0];
			p.ApplyHarmonyPatches = false;
			p.BuildItems = new BuildItem[] { root };
			p.BuildAction = BuildAction.JustBuildFiles;
			EditorUtility.SetDirty(p);
			AssetDatabase.SaveAssets();
			SelectProfile(p);
		}

		private static string PackageVersion(string manifest)
		{
			Match m = Regex.Match(File.ReadAllText(manifest), "\"version_number\"\\s*:\\s*\"(\\d+\\.\\d+\\.\\d+)\"");
			if (!m.Success) throw new Exception("[StashBags] no x.y.z version_number in " + manifest);
			return m.Groups[1].Value;
		}

		private static void SelectProfile(BuildProfile p)
		{
			MeatKitCache.LastSelectedProfile = p;
			// BuildWindow keeps the profile it showed last; point it at ours too.
			FieldInfo f = typeof(BuildWindow).GetField("_selectedProfileInternal", BindingFlags.NonPublic | BindingFlags.Static);
			if (f != null) f.SetValue(null, p);
		}

		// ---------- small helpers ----------

		private static T LoadOrCreate<T>(string path) where T : ScriptableObject
		{
			T a = AssetDatabase.LoadAssetAtPath<T>(path);
			if (a != null) return a;
			a = ScriptableObject.CreateInstance<T>();
			AssetDatabase.CreateAsset(a, path);
			return a;
		}

		private static void Folder(string path)
		{
			if (AssetDatabase.IsValidFolder(path)) return;
			int cut = path.LastIndexOf('/');
			Folder(path.Substring(0, cut));
			AssetDatabase.CreateFolder(path.Substring(0, cut), path.Substring(cut + 1));
		}

		private static void CopyIn(string from, string assetPath)
		{
			File.Copy(from, Path.GetFullPath(assetPath), true);
			AssetDatabase.ImportAsset(assetPath, ImportAssetOptions.ForceUpdate);
		}
	}
}
