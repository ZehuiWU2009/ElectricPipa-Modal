// swift-tools-version: 5.9
// Created by Zehui Wu (吴泽荟) on 2026/11/18.

import PackageDescription

let package = Package(
    name: "ElectricPipaKit",
    platforms: [.iOS(.v17), .macOS(.v13)],
    products: [
        .library(name: "ElectricPipaKit", targets: ["ElectricPipaKit"]),
        .executable(name: "pipa-render", targets: ["PipaRender"])
    ],
    targets: [
        .target(name: "ElectricPipaKit", resources: [.process("Resources")]),
        .executableTarget(name: "PipaRender", dependencies: ["ElectricPipaKit"]),
        .testTarget(name: "ElectricPipaKitTests", dependencies: ["ElectricPipaKit"], resources: [.process("Fixtures")])
    ]
)
