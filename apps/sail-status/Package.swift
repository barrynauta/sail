// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "SailStatus",
    platforms: [.macOS(.v15)],
    targets: [
        .executableTarget(name: "SailStatus", path: "Sources/SailStatus"),
        .testTarget(name: "SailStatusTests", dependencies: ["SailStatus"], path: "Tests/SailStatusTests"),
    ]
)
