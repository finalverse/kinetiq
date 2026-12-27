// Link the existing Viewer X navigation type without starting an interactive session.
import Foundation
guard let rows = try? JSONDecoder().decode([[Double]].self, from: FileHandle.standardInput.readDataToEndOfFile()) else {exit(2)}
guard let navigation = WorldseedNavigation(authored: rows), let lamp = rows.first else { exit(2) }
guard let eye = navigation.move(eye: [0,1.65,3], yaw: 0, forward: 0.25, right: 0),
      navigation.move(eye: [lamp[0],1.65,-lamp[1]+lamp[3]/2+0.38], yaw: 0, forward: 0.3, right: 0) == nil
else {exit(3)}
FileHandle.standardOutput.write(try JSONEncoder().encode(eye))
