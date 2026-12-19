// swift-tools-version: 5.9
// Created by Zehui Wu (吴泽荟) on 2026/12/18.

import PackageDescription
let package = Package(
    name: "ElectricPipaKit",
    platforms: [.iOS(.v17), .macOS(.v13)],
    products: [.library(name: "ElectricPipaKit", targets: ["ElectricPipaKit"])],
    targets: [
        .target(name: "ElectricPipaKit", resources: [.process("Resources")]),
        .testTarget(name: "KitTests", dependencies: ["ElectricPipaKit"])
    ]
)
