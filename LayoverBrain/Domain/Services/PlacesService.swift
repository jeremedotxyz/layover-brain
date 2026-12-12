import Foundation
import MapKit

/// Places around a hotel, one MapKit search per `PlaceCategory`.
///
/// Order inside a category is MapKit's relevance order. A category that
/// throws comes back empty; if every category throws and nothing is left,
/// `state` is `.failed` instead of pretending the block is empty.
@MainActor
@Observable
final class PlacesService {
    /// Places must fall inside this straight-line radius of the hotel.
    static let searchRadius = Miles(3)

    /// Cap per category. Fewer, better picks beat a long tail.
    static let maxResultsPerCategory = 5

    var highlights = NearbyHighlights()
    var state: SearchState = .idle

    func search(around hotel: Hotel) async {
        state = .loading
        highlights = NearbyHighlights()

        let outcomes = await searchAll(around: hotel)
        var placesByCategory: [PlaceCategory: [Place]] = [:]
        var failures: [String] = []
        for category in PlaceCategory.allCases {
            switch outcomes[category] {
            case .found(let places):
                placesByCategory[category] = places
            case .failed(let message):
                placesByCategory[category] = []
                if !failures.contains(message) {
                    failures.append(message)
                }
            case nil:
                placesByCategory[category] = []
                let message = "\(category.title) did not return"
                if !failures.contains(message) {
                    failures.append(message)
                }
            }
        }

        highlights = NearbyHighlights(placesByCategory: placesByCategory)
        if !highlights.isEmpty {
            state = .loaded
        } else if !failures.isEmpty {
            state = .failed(failures.joined(separator: "\n"))
        } else {
            state = .empty
        }
    }

    private func searchAll(around hotel: Hotel) async -> [PlaceCategory: CategoryOutcome] {
        await withTaskGroup(of: CategorySearch.self) { group in
            for category in PlaceCategory.allCases {
                group.addTask { @MainActor in
                    await self.searchCategory(category, around: hotel)
                }
            }
            var outcomes: [PlaceCategory: CategoryOutcome] = [:]
            for await result in group {
                outcomes[result.category] = result.outcome
            }
            return outcomes
        }
    }

    private func searchCategory(_ category: PlaceCategory, around hotel: Hotel) async -> CategorySearch {
        let request = MKLocalSearch.Request()
        request.naturalLanguageQuery = category.searchQuery
        request.region = searchRegion(center: hotel.coordinate, radius: Self.searchRadius)
        request.resultTypes = .pointOfInterest

        do {
            let response = try await MKLocalSearch(request: request).start()
            var found: [Place] = []
            var seen = Set<String>()
            for item in response.mapItems {
                let place = Place(mapItem: item, category: category, hotel: hotel)
                guard place.distance <= Self.searchRadius else { continue }
                guard seen.insert(place.id).inserted else { continue }
                found.append(place)
                if found.count >= Self.maxResultsPerCategory { break }
            }
            return CategorySearch(category: category, outcome: .found(found))
        } catch {
            return CategorySearch(category: category, outcome: .failed(error.localizedDescription))
        }
    }
}

fileprivate struct CategorySearch: Sendable {
    let category: PlaceCategory
    let outcome: CategoryOutcome
}

fileprivate enum CategoryOutcome: Sendable {
    case found([Place])
    case failed(String)
}
