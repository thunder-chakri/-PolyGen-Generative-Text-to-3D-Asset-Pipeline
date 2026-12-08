import React, { Suspense, useEffect, useMemo, useState } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { Center, ContactShadows, Grid, OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

function ProceduralEnvironment({ preset }) {
  const { gl, scene } = useThree();

  useEffect(() => {
    const pmrem = new THREE.PMREMGenerator(gl);
    const envScene = new RoomEnvironment();
    const renderTarget = pmrem.fromScene(envScene, 0.04);
    scene.environment = renderTarget.texture;
    scene.environmentIntensity = preset === "night" ? 0.55 : preset === "sunset" ? 0.85 : 1.1;
    return () => {
      scene.environment = null;
      renderTarget.dispose();
      pmrem.dispose();
      envScene.dispose();
    };
  }, [gl, scene, preset]);

  return null;
}

function LoadedGLBModel({ url, wireframe }) {
  const [sceneObj, setSceneObj] = useState(null);

  useEffect(() => {
    if (!url) return;
    let active = true;
    const loader = new GLTFLoader();
    loader.load(url, (gltf) => {
      if (!active) return;
      gltf.scene.traverse((child) => {
        if (child.isMesh && child.material) {
          child.castShadow = true;
          child.receiveShadow = true;
          child.material.wireframe = wireframe;
        }
      });
      setSceneObj(gltf.scene);
    });
    return () => {
      active = false;
    };
  }, [url, wireframe]);

  if (!sceneObj) return null;
  return <primitive object={sceneObj} />;
}

function ThreeGroupModel({ group, wireframe }) {
  const cloned = useMemo(() => {
    if (!group) return null;
    const copy = group.clone();
    copy.traverse((child) => {
      if (child.isMesh && child.material) {
        child.material = child.material.clone();
        child.material.wireframe = wireframe;
      }
    });
    return copy;
  }, [group, wireframe]);

  if (!cloned) return null;
  return <primitive object={cloned} />;
}

const LIGHTING = {
  studio: { key: "#ffffff", fill: "#7dd3fc", rim: "#818cf8", bg: "radial-gradient(circle at 50% 35%, #192942 0%, #070b13 85%)" },
  sunset: { key: "#fdba74", fill: "#f472b6", rim: "#fb923c", bg: "radial-gradient(circle at 50% 35%, #2b1829 0%, #090b14 85%)" },
  night: { key: "#38bdf8", fill: "#6366f1", rim: "#22d3ee", bg: "radial-gradient(circle at 50% 35%, #0b162a 0%, #04060c 85%)" },
};

export default function SceneViewer({ glbUrl, threeGroup, wireframe, autoRotate, showGrid, envPreset }) {
  const lights = LIGHTING[envPreset] || LIGHTING.studio;

  return (
    <div style={{ width: "100%", height: "100%", minHeight: 560, background: lights.bg }}>
      <Canvas shadows camera={{ position: [2.2, 1.5, 2.4], fov: 42 }}>
        <ProceduralEnvironment preset={envPreset} />
        <ambientLight intensity={0.45} />
        <directionalLight position={[4, 6, 4]} intensity={1.8} color={lights.key} castShadow />
        <directionalLight position={[-4, 3, -3]} intensity={0.8} color={lights.fill} />
        <pointLight position={[0, 2.5, -3]} intensity={1.1} color={lights.rim} />

        <Suspense fallback={null}>
          <Center>
            {threeGroup ? (
              <ThreeGroupModel group={threeGroup} wireframe={wireframe} />
            ) : (
              <LoadedGLBModel url={glbUrl} wireframe={wireframe} />
            )}
          </Center>
          <ContactShadows position={[0, -1.05, 0]} opacity={0.45} scale={6} blur={2.2} far={3} />
        </Suspense>

        {showGrid && (
          <Grid
            position={[0, -1.06, 0]}
            args={[10, 10]}
            cellColor="#1e293b"
            sectionColor="#334155"
            fadeDistance={10}
          />
        )}
        <OrbitControls makeDefault autoRotate={autoRotate} autoRotateSpeed={1.6} enableDamping />
      </Canvas>
    </div>
  );
}
