#!/usr/bin/env python3
import os
import numpy as np
import trimesh
import xml.etree.ElementTree as ET

def best_fit_primitive(mesh):
    """Choose the best primitive (box, sphere, cylinder) and return (xml_string, offset)."""
    # Box
    box_extents = mesh.bounding_box.extents
    box_center = mesh.bounding_box.centroid
    box_vol = np.prod(box_extents)

    # Sphere
    sphere = mesh.bounding_sphere
    sphere_vol = (4/3) * np.pi * sphere.primitive.radius**3

    # Cylinder (aligned with z-axis)
    cyl = mesh.bounding_cylinder
    cyl_vol = np.pi * cyl.primitive.radius**2 * cyl.primitive.height
    cyl_center = cyl.primitive.transform[:3, 3]

    # Pick best (smallest volume)
    vols = [("box", box_vol), ("sphere", sphere_vol), ("cylinder", cyl_vol)]
    best = min(vols, key=lambda x: x[1])[0]

    if best == "box":
        geom = f'<box size="{box_extents[0]:.4f} {box_extents[1]:.4f} {box_extents[2]:.4f}"/>'
        offset = box_center
    elif best == "sphere":
        geom = f'<sphere radius="{sphere.primitive.radius:.4f}"/>'
        offset = sphere.primitive.center
    else:
        geom = f'<cylinder radius="{cyl.primitive.radius:.4f}" length="{cyl.primitive.height:.4f}"/>'
        offset = cyl_center

    return geom, offset


def process_urdf(input_urdf, output_urdf):
    tree = ET.parse(input_urdf)
    root = tree.getroot()

    for link in root.findall("link"):
        for coll in link.findall("collision"):
            geom = coll.find("geometry")
            mesh_tag = geom.find("mesh")
            if mesh_tag is None:
                continue

            mesh_file = mesh_tag.attrib["filename"]
            if mesh_file.startswith("package://"):
                mesh_file = mesh_file.split("package://g1_dex3_interface/robots/g1_description/")[-1]

            if not os.path.exists(mesh_file):
                print(f"⚠️ Skipping {mesh_file}, not found")
                continue

            # Load mesh
            mesh = trimesh.load(mesh_file, force="mesh")

            # Replace with primitive
            new_geom, offset = best_fit_primitive(mesh)

            # Remove old geometry
            coll.remove(geom)

            # Create new geometry + origin
            new_geom_tag = ET.Element("geometry")
            new_geom_tag.append(ET.fromstring(new_geom))

            origin_tag = ET.Element("origin")
            origin_tag.set("xyz", f"{offset[0]:.4f} {offset[1]:.4f} {offset[2]:.4f}")
            origin_tag.set("rpy", "0 0 0")

            coll.insert(0, origin_tag)
            coll.insert(1, new_geom_tag)

    # Save output URDF
    ET.indent(tree, space="  ")
    tree.write(output_urdf, encoding="utf-8", xml_declaration=True)
    print(f"✅ Processed URDF saved as {output_urdf}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Convert URDF meshes to bounding primitives")
    parser.add_argument("input", help="Input URDF file")
    parser.add_argument("output", help="Output URDF file")
    args = parser.parse_args()

    process_urdf(args.input, args.output)
