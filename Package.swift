// swift-tools-version:6.0
import PackageDescription

let package = Package(
    name: "Comeback",
    platforms: [.macOS(.v15)],
    targets: [
        .target(name: "ComebackCore", swiftSettings: [.swiftLanguageMode(.v5)]),
        .executableTarget(name: "Comeback", dependencies: ["ComebackCore"],
                          swiftSettings: [.swiftLanguageMode(.v5)]),
        .testTarget(name: "ComebackCoreTests", dependencies: ["ComebackCore"],
                    swiftSettings: [.swiftLanguageMode(.v5)]),
    ]
)
